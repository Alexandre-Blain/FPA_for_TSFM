"""Independent-stream conditional q50 sampling for original Chronos-T5.

This adapter never loads a model. Decoder calls always receive the complete
decoder-start + forecast prefix, with decoder KV caching disabled. Encoder-only
reuse is opt-in and requires a successful policy parity check at each batch size
used. The caller owns budgets, immutable checkpoint publication and stream names.
"""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import time
from typing import Callable, Sequence

import torch

from chronos_decoding import (
    _decoder_start_token_id,
    _mask_to_chronos_value_tokens,
    _sampling_logits,
    decode_token_samples_to_values,
)


POLICY = "q50_valid_mask_T1_topk50_ties_topp1"


def _state_hash(generator: torch.Generator) -> str:
    return hashlib.sha256(generator.get_state().cpu().numpy().tobytes()).hexdigest()


def q50_details(logits: torch.Tensor, config) -> dict[str, torch.Tensor]:
    """Use the legacy float-dtype policy, while separating p from effective q.

    ``q_weights`` are the original softmax weights passed to torch.multinomial.
    ``q`` normalizes their float64 representation, matching the probability law
    induced by relative weights. Threshold ties are retained, including >50 IDs.
    Full probability vectors are transient and are not returned by sample().
    """
    if logits.ndim != 2 or logits.shape[-1] != int(config.n_tokens):
        raise ValueError("Expected [paths, configured vocabulary] logits")
    masked = _mask_to_chronos_value_tokens(logits, config)
    if torch.isnan(masked).any() or torch.isposinf(masked).any():
        raise ValueError("Non-finite valid logits")
    if not torch.isfinite(masked).any(dim=-1).all():
        raise ValueError("No finite valid-token support")
    p = torch.softmax(masked, dim=-1)
    filtered = _sampling_logits(masked, 1.0, 50)
    q_weights = torch.softmax(filtered, dim=-1)
    raw_mass = q_weights.double().sum(dim=-1)
    q = q_weights.double() / raw_mass[:, None]
    k = min(50, masked.shape[-1])
    threshold = torch.topk(masked, k=k, dim=-1).values[:, -1]
    retained = torch.isfinite(filtered)
    entropy = -(torch.where(q > 0, q * q.clamp_min(torch.finfo(q.dtype).tiny).log(), 0.)).sum(-1)
    return {"p": p, "q": q, "q_weights": q_weights,
            "top50_threshold": threshold, "q50_support_count": retained.sum(-1),
            "top50_p_mass": (p.double() * retained).sum(-1),
            "q50_raw_mass": raw_mass, "entropy_q50": entropy,
            "support": retained}


@dataclass(frozen=True)
class SampleBatch:
    """CPU tensors; probability columns correspond only to newly drawn tokens."""
    tokens: torch.Tensor
    values: torch.Tensor
    p_sel: torch.Tensor
    q_sel: torch.Tensor
    top50_threshold: torch.Tensor
    q50_support_count: torch.Tensor
    top50_p_mass: torch.Tensor
    q50_raw_mass: torch.Tensor
    entropy_q50: torch.Tensor
    prefix_length: int
    metadata: dict

    @property
    def generated_tokens(self) -> torch.Tensor:
        return self.tokens[:, self.prefix_length:]

    def arrays(self) -> dict:
        """Arrays ready for an atomic NPZ; the caller separately stores metadata."""
        return {name: getattr(self, name).numpy() for name in (
            "tokens", "values", "p_sel", "q_sel", "top50_threshold",
            "q50_support_count", "top50_p_mass", "q50_raw_mass", "entropy_q50")}


class SequentialSampler:
    """One context, complete forecast histories and separate RNG for each row.

    Different rows may contain different prefixes, but lengths within one batch
    must match. Creating a fresh generator from a stable per-path seed makes
    draw order and checkpoint batch boundaries independent of other paths.
    """

    def __init__(self, model, config, tokenizer, input_ids, attention_mask, scale,
                 *, should_continue: Callable[[], object] | None = None):
        if model.training:
            raise ValueError("Sequential sampling requires model.eval()")
        if input_ids.ndim != 2 or input_ids.shape[0] != 1:
            raise ValueError("Exactly one encoded context is required")
        if attention_mask.shape != input_ids.shape:
            raise ValueError("Attention mask/context shapes differ")
        self.model, self.config, self.tokenizer = model, config, tokenizer
        self.device = next(model.parameters()).device
        self.input_ids = input_ids.to(self.device)
        self.attention_mask = attention_mask.to(self.device)
        self.scale = torch.as_tensor(scale).to(self.device)
        if self.scale.numel() != 1 or not torch.isfinite(self.scale).all() or not (self.scale > 0).all():
            raise ValueError("One finite positive tokenizer scale is required")
        self.start_id = _decoder_start_token_id(model, config)
        self.should_continue = should_continue
        self.encoder = None
        self.validated_batch_sizes: set[int] = set()
        self.encoder_cache_enabled = False
        self.encoder_calls = self.decoder_calls = 0
        self.encoder_seconds = self.model_seconds = 0.

    def _check(self):
        if self.model.training:
            raise ValueError("Model was switched out of eval mode")
        if self.should_continue is not None and self.should_continue() is False:
            raise InterruptedError("Sampling stopped by caller budget guard")

    def _prefixes(self, prefixes: Sequence[Sequence[int]]) -> torch.Tensor:
        rows = [tuple(int(t) for t in prefix) for prefix in prefixes]
        if not rows or len({len(row) for row in rows}) != 1:
            raise ValueError("Nonempty batch must have equal prefix lengths")
        if any(t < self.config.n_special_tokens or t >= self.config.n_tokens
               or t in {self.config.pad_token_id, self.config.eos_token_id}
               for row in rows for t in row):
            raise ValueError("Prefix contains a non-value token")
        return torch.tensor(rows, dtype=torch.long, device=self.device)

    @torch.no_grad()
    def _encode(self):
        if self.encoder is None:
            self._check()
            started = time.perf_counter()
            self.encoder = self.model.get_encoder()(
                input_ids=self.input_ids, attention_mask=self.attention_mask,
                use_cache=False, return_dict=True)
            self.encoder_seconds += time.perf_counter() - started
            self.encoder_calls += 1

    @torch.no_grad()
    def _logits(self, tokens: torch.Tensor, *, cached_encoder: bool) -> torch.Tensor:
        self._check()
        n = len(tokens)
        start = torch.full((n, 1), self.start_id, dtype=torch.long, device=self.device)
        kwargs = {"attention_mask": self.attention_mask.expand(n, -1),
                  "decoder_input_ids": torch.cat((start, tokens), dim=-1),
                  "use_cache": False, "return_dict": True}
        if cached_encoder:
            self._encode()
            from transformers.modeling_outputs import BaseModelOutput
            kwargs["encoder_outputs"] = BaseModelOutput(
                last_hidden_state=self.encoder.last_hidden_state.expand(n, -1, -1))
        else:
            kwargs["input_ids"] = self.input_ids.expand(n, -1)
            self.encoder_calls += 1
        started = time.perf_counter()
        result = self.model(**kwargs)
        self.model_seconds += time.perf_counter() - started
        self.decoder_calls += 1
        return result.logits[:, -1]

    @torch.no_grad()
    def validate_encoder_cache(self, prefixes, *, atol=1e-6, rtol=1e-4) -> dict:
        """Compare full-history policy with/without encoder reuse, then enable it.

        Exact q50 support equality is required in addition to probability parity.
        A failed check never adds this batch size. No RNG is advanced by checks.
        """
        tokens = self._prefixes(prefixes)
        plain_logits = self._logits(tokens, cached_encoder=False)
        reused_logits = self._logits(tokens, cached_encoder=True)
        plain = q50_details(plain_logits, self.config)
        reused = q50_details(reused_logits, self.config)
        support_equal = torch.equal(plain["support"], reused["support"])
        p_equal = torch.allclose(plain["p"], reused["p"], atol=atol, rtol=rtol)
        q_equal = torch.allclose(plain["q"], reused["q"], atol=atol, rtol=rtol)
        receipt = {"batch_size": len(tokens), "prefix_length": tokens.shape[1],
                   "support_exact": support_equal, "p_close": p_equal, "q_close": q_equal,
                   "p_max_abs": float((plain["p"] - reused["p"]).abs().max()),
                   "q_max_abs": float((plain["q"] - reused["q"]).abs().max()),
                   "logit_max_abs": float((plain_logits - reused_logits).abs().max()),
                   "atol": float(atol), "rtol": float(rtol),
                   "decoder_conditioning": "decoder_start + complete forecast prefix; use_cache=False"}
        if not support_equal or not p_equal or not q_equal:
            raise ValueError(f"Encoder-only reuse failed policy parity: {receipt}")
        self.validated_batch_sizes.add(len(tokens))
        self.encoder_cache_enabled = True
        return receipt

    @torch.no_grad()
    def sample(self, prefixes, steps: int, *, seeds=None, generators=None) -> SampleBatch:
        """Draw independent continuations; never return/publish a partial batch.

        Supply either one deterministic seed per path or distinct generators.
        Caller-supplied generators advance in place; seed-created ones are local.
        Identical initial generator states within a batch are rejected, because
        common random numbers are not part of this independent pilot.
        """
        tokens = self._prefixes(prefixes)
        n, prefix_length = tokens.shape
        if isinstance(steps, bool) or int(steps) != steps or steps <= 0:
            raise ValueError("Positive integer number of new tokens required")
        steps = int(steps)
        if (seeds is None) == (generators is None):
            raise ValueError("Supply exactly one of seeds or generators")
        seed_values = None
        if seeds is not None:
            seed_values = [int(seed) for seed in seeds]
            if len(seed_values) != n or len(set(seed_values)) != n:
                raise ValueError("One distinct seed is required per path")
            if any(seed < 0 or seed > 2**64 - 1 for seed in seed_values):
                raise ValueError("Seed outside torch's unsigned 64-bit range")
            generators = [torch.Generator(device=self.device).manual_seed(seed) for seed in seed_values]
        else:
            generators = list(generators)
            if len(generators) != n or len({id(g) for g in generators}) != n:
                raise ValueError("One distinct generator is required per path")
            if any(torch.device(g.device) != self.device for g in generators):
                raise ValueError("Generator and model devices differ")
        initial_states = [_state_hash(g) for g in generators]
        if len(set(initial_states)) != n:
            raise ValueError("Identical per-path RNG states would couple independent paths")
        if self.encoder_cache_enabled and n not in self.validated_batch_sizes:
            raise ValueError("This encoder-reuse batch size has not passed parity")
        outputs = {key: [] for key in ("p_sel", "q_sel", "top50_threshold", "q50_support_count",
                                      "top50_p_mass", "q50_raw_mass", "entropy_q50")}
        counters_before = (self.encoder_calls, self.decoder_calls)
        started = time.perf_counter()
        for _ in range(steps):
            details = q50_details(self._logits(tokens, cached_encoder=self.encoder_cache_enabled), self.config)
            selected = torch.cat([torch.multinomial(details["q_weights"][i], 1, generator=g)
                                  for i, g in enumerate(generators)])
            rows = torch.arange(n, device=self.device)
            outputs["p_sel"].append(details["p"][rows, selected].double().cpu())
            outputs["q_sel"].append(details["q"][rows, selected].cpu())
            for key in outputs.keys() - {"p_sel", "q_sel"}:
                outputs[key].append(details[key].detach().cpu())
            tokens = torch.cat((tokens, selected[:, None]), dim=-1)
        result_tokens = tokens.cpu()
        values = decode_token_samples_to_values(self.tokenizer, result_tokens, self.scale.cpu())
        arrays = {key: torch.stack(value, dim=-1) for key, value in outputs.items()}
        elapsed = time.perf_counter() - started
        return SampleBatch(tokens=result_tokens, values=values, prefix_length=prefix_length,
                           metadata={"policy": POLICY, "temperature": 1., "top_k": 50, "top_p": 1.,
                                     "top_k_ties_retained": True, "seeds": seed_values,
                                     "generator_initial_state_sha256": initial_states,
                                     "generator_final_state_sha256": [_state_hash(g) for g in generators],
                                     "decoder_conditioning": "decoder_start + complete history",
                                     "decoder_kv_cache": False, "encoder_reused": self.encoder_cache_enabled,
                                     "encoder_calls": self.encoder_calls - counters_before[0],
                                     "decoder_calls": self.decoder_calls - counters_before[1],
                                     "elapsed_seconds": elapsed,
                                     "full_logits_retained": False, "activations_retained": False,
                                     "probability_columns": "newly sampled tokens only; p_sel is untruncated valid softmax; q_sel is normalized sampling weight"},
                           **arrays)
