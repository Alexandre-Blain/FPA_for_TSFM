"""Offline conditional-generation gates, without pretrained model access."""
from types import SimpleNamespace

import pytest
import torch

from chronos_decoding import decode_tokens_manual
from chronos_exploratory import policy_probabilities
from chronos_io import ChronosConfigLite, create_tokenizer_from_config
from chronos_sequential_sampler import SequentialSampler, q50_details


class HistoryModel(torch.nn.Module):
    """Logits depend on every history token and context; no attention shortcuts."""
    def __init__(self, *, break_encoder_reuse=False):
        super().__init__()
        self.marker = torch.nn.Parameter(torch.zeros(()))
        self.config = SimpleNamespace(decoder_start_token_id=0)
        self.calls = []
        self.break_encoder_reuse = break_encoder_reuse
        self.eval()

    def get_encoder(self):
        def encode(input_ids, attention_mask, **kwargs):
            return SimpleNamespace(last_hidden_state=(input_ids * attention_mask).float()[..., None])
        return encode

    def forward(self, *, attention_mask, decoder_input_ids, input_ids=None,
                encoder_outputs=None, use_cache=None, **kwargs):
        assert use_cache is False
        self.calls.append(decoder_input_ids.detach().clone())
        if encoder_outputs is None:
            hidden = (input_ids * attention_mask).float()
        else:
            hidden = encoder_outputs.last_hidden_state[..., 0]
        context = hidden.sum(-1)
        positions = torch.arange(1, decoder_input_ids.shape[1] + 1)
        complete_history = (decoder_input_ids * positions).sum(-1).float()
        center = (complete_history + context).remainder(60) + 2
        ids = torch.arange(70).float()
        scores = -(ids[None, :] - center[:, None]).abs() / 4
        if encoder_outputs is not None and self.break_encoder_reuse:
            scores = scores.flip(-1)
        return SimpleNamespace(logits=scores[:, None, :].expand(-1, decoder_input_ids.shape[1], -1))


@pytest.fixture
def sampler_bundle():
    config = ChronosConfigLite(
        tokenizer_class="MeanScaleUniformBins", tokenizer_kwargs={"low_limit": -5., "high_limit": 5.},
        context_length=512, prediction_length=32, n_tokens=70, n_special_tokens=2,
        pad_token_id=0, eos_token_id=1, use_eos_token=True, model_type="seq2seq")
    tokenizer = create_tokenizer_from_config(config)
    model = HistoryModel()
    ids, mask, scale = tokenizer.context_input_transform(torch.tensor([[1., 2., 3., 4.]]))
    sampler = SequentialSampler(model, config, tokenizer, ids, mask, scale)
    return model, config, tokenizer, ids, mask, scale, sampler


def test_q50_is_legacy_policy_and_retains_all_threshold_ties(sampler_bundle):
    _, config, *_ = sampler_bundle
    logits = torch.ones(3, 70)
    logits[:, :2] = 1000  # Special tokens must not enter the top-50 threshold.
    result = q50_details(logits, config)
    torch.testing.assert_close(result["q_weights"], policy_probabilities(logits, config), atol=0, rtol=0)
    assert result["q50_support_count"].tolist() == [68, 68, 68]
    assert result["top50_threshold"].tolist() == [1., 1., 1.]
    assert result["q_weights"][:, :2].sum() == 0
    torch.testing.assert_close(result["q"].sum(-1), torch.ones(3, dtype=torch.float64))


def test_raw_tokens_decode_and_p_q_have_different_measures(sampler_bundle):
    model, config, tokenizer, _, _, scale, sampler = sampler_bundle
    result = sampler.sample([[3, 4], [3, 4]], 4, seeds=[101, 102])
    assert result.tokens.shape == result.values.shape == (2, 6)
    assert result.generated_tokens.shape == result.p_sel.shape == (2, 4)
    assert (result.q_sel > result.p_sel).all()
    assert result.metadata["encoder_calls"] == result.metadata["decoder_calls"] == 4
    assert not result.metadata["full_logits_retained"]
    assert not result.metadata["activations_retained"]
    expected = tokenizer.output_transform(result.tokens[None], scale).squeeze(0)
    torch.testing.assert_close(result.values, expected)
    for step, decoder in enumerate(model.calls):
        assert decoder[:, 0].eq(0).all()
        torch.testing.assert_close(decoder[:, 1:], result.tokens[:, :2 + step])
    assert result.arrays()["tokens"].shape == (2, 6)


def test_independent_streams_are_invariant_to_batch_boundary_and_row_order(sampler_bundle):
    _, _, _, _, _, _, sampler = sampler_bundle
    prefixes = [[2, 3], [4, 5], [6, 7], [8, 9]]
    seeds = [123, 124, 125, 126]
    whole = sampler.sample(prefixes, 5, seeds=seeds)
    singles = [sampler.sample([prefix], 5, seeds=[seed]) for prefix, seed in zip(prefixes, seeds)]
    torch.testing.assert_close(whole.tokens, torch.cat([item.tokens for item in singles]), atol=0, rtol=0)
    torch.testing.assert_close(whole.q_sel, torch.cat([item.q_sel for item in singles]), atol=0, rtol=0)
    reordered = sampler.sample(prefixes[::-1], 5, seeds=seeds[::-1])
    torch.testing.assert_close(whole.tokens, reordered.tokens.flip(0), atol=0, rtol=0)
    # A resumed unfinalized batch reconstructs exactly from its frozen seeds.
    resumed = sampler.sample(prefixes, 5, seeds=seeds)
    torch.testing.assert_close(whole.tokens, resumed.tokens, atol=0, rtol=0)


def test_sample_matches_legacy_manual_complete_prefix_reference(sampler_bundle):
    model, config, _, ids, mask, _, sampler = sampler_bundle
    actual = sampler.sample([[3, 7, 9]], 5, seeds=[4433])
    expected = decode_tokens_manual(model, config, ids, mask, prediction_length=8,
                                   forced_prefix_tokens=[3, 7, 9], top_k=50,
                                   generator=torch.Generator().manual_seed(4433), show_progress=False)
    torch.testing.assert_close(actual.tokens, expected, rtol=0, atol=0)
    different = sampler.sample([[4, 7, 9]], 5, seeds=[4433])
    assert not torch.equal(actual.generated_tokens, different.generated_tokens)


def test_encoder_reuse_requires_actual_batch_size_parity_and_keeps_history(sampler_bundle):
    _, _, _, _, _, _, sampler = sampler_bundle
    before = sampler.sample([[3, 7], [5, 6]], 5, seeds=[234, 235])
    receipt = sampler.validate_encoder_cache([[3, 7], [5, 6]])
    assert receipt["support_exact"] and receipt["q_max_abs"] == 0
    after = sampler.sample([[3, 7], [5, 6]], 5, seeds=[234, 235])
    torch.testing.assert_close(before.tokens, after.tokens, atol=0, rtol=0)
    torch.testing.assert_close(before.p_sel, after.p_sel, atol=0, rtol=0)
    assert after.metadata["encoder_calls"] == 0
    assert after.metadata["decoder_calls"] == 5
    with pytest.raises(ValueError, match="batch size"):
        sampler.sample([[3, 7]], 2, seeds=[123])
    sampler.validate_encoder_cache([[3, 7]])
    assert sampler.sample([[3, 7]], 2, seeds=[123]).metadata["encoder_reused"]


def test_failed_encoder_parity_does_not_enable_reuse(sampler_bundle):
    _, config, tokenizer, ids, mask, scale, _ = sampler_bundle
    sampler = SequentialSampler(HistoryModel(break_encoder_reuse=True), config, tokenizer, ids, mask, scale)
    with pytest.raises(ValueError, match="failed policy parity"):
        sampler.validate_encoder_cache([[3, 7]])
    assert not sampler.encoder_cache_enabled
    assert sampler.validated_batch_sizes == set()


def test_caller_supplied_generators_resume_exactly_without_global_rng(sampler_bundle):
    *_, sampler = sampler_bundle
    global_state = torch.random.get_rng_state().clone()
    generator = torch.Generator().manual_seed(156)
    first = sampler.sample([[]], 3, generators=[generator])
    continuation = sampler.sample([first.tokens[0].tolist()], 5, generators=[generator])
    whole = sampler.sample([[]], 8, seeds=[156])
    torch.testing.assert_close(continuation.tokens, whole.tokens, atol=0, rtol=0)
    torch.testing.assert_close(continuation.q_sel, whole.q_sel[:, 3:], atol=0, rtol=0)
    assert first.metadata["generator_final_state_sha256"] == continuation.metadata["generator_initial_state_sha256"]
    torch.testing.assert_close(torch.random.get_rng_state(), global_state, atol=0, rtol=0)


def test_budget_interruption_never_returns_partial_batch_and_seed_replay_is_exact(sampler_bundle):
    *_, sampler = sampler_bundle
    count = 0
    def guard():
        nonlocal count
        count += 1
        return count < 3
    sampler.should_continue = guard
    with pytest.raises(InterruptedError, match="budget guard"):
        sampler.sample([[]], 8, seeds=[199])
    sampler.should_continue = None
    resumed = sampler.sample([[]], 8, seeds=[199])
    repeated = sampler.sample([[]], 8, seeds=[199])
    torch.testing.assert_close(resumed.tokens, repeated.tokens, atol=0, rtol=0)


def test_invalid_prefix_seed_and_rng_coupling_are_rejected(sampler_bundle):
    *_, sampler = sampler_bundle
    with pytest.raises(ValueError, match="equal prefix lengths"):
        sampler.sample([[3], [3, 4]], 1, seeds=[1, 2])
    with pytest.raises(ValueError, match="non-value"):
        sampler.sample([[1]], 1, seeds=[1])
    with pytest.raises(ValueError, match="distinct seed"):
        sampler.sample([[], []], 1, seeds=[1, 1])
    with pytest.raises(ValueError, match="Identical per-path"):
        sampler.sample([[], []], 1, generators=[torch.Generator().manual_seed(1), torch.Generator().manual_seed(1)])
    with pytest.raises(ValueError, match="exactly one"):
        sampler.sample([[]], 1)


def test_tiny_random_t5_encoder_reuse_and_complete_decoder_history():
    from transformers import T5Config, T5ForConditionalGeneration
    with torch.random.fork_rng():
        torch.manual_seed(512)
        model = T5ForConditionalGeneration(T5Config(vocab_size=70, d_model=16, d_ff=32,
                    d_kv=8, num_heads=2, num_layers=1, num_decoder_layers=1,
                    dropout_rate=0., decoder_start_token_id=0, pad_token_id=0, eos_token_id=1)).eval()
    config = ChronosConfigLite(tokenizer_class="MeanScaleUniformBins", tokenizer_kwargs={"low_limit": -5., "high_limit": 5.},
                    context_length=512, prediction_length=32, n_tokens=70, n_special_tokens=2,
                    pad_token_id=0, eos_token_id=1, use_eos_token=True, model_type="seq2seq")
    tokenizer = create_tokenizer_from_config(config)
    ids, mask, scale = tokenizer.context_input_transform(torch.tensor([[1., 2., 3.]]))
    sampler = SequentialSampler(model, config, tokenizer, ids, mask, scale)
    prefixes = [[3, 5, 7], [4, 6, 8]]
    before = sampler.sample(prefixes, 4, seeds=[40, 41])
    sampler.validate_encoder_cache(prefixes)
    after = sampler.sample(prefixes, 4, seeds=[40, 41])
    torch.testing.assert_close(before.tokens, after.tokens, atol=0, rtol=0)
    torch.testing.assert_close(before.q_sel, after.q_sel, atol=1e-6, rtol=1e-4)
