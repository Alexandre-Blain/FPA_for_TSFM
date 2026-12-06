import numpy as np
import pytest
from chronos_layer_geometry import BlockCapture, parity, source_ridge
from chronos_whitebox_topology import fixed_ridge


def test_hooks_capture_real_t5_blocks_without_modifying_outputs():
    import torch
    from transformers import T5Config,T5ForConditionalGeneration
    with torch.random.fork_rng():
        torch.manual_seed(19)
        model=T5ForConditionalGeneration(T5Config(vocab_size=16,d_model=8,d_ff=16,d_kv=4,num_heads=2,
                 num_layers=2,num_decoder_layers=2,dropout_rate=0.,decoder_start_token_id=0)).eval()
        ids=torch.tensor([[3,4,5]]);decoder=torch.tensor([[0,6,7]])
        with torch.inference_mode():
            plain=model(input_ids=ids,decoder_input_ids=decoder,output_hidden_states=True)
            with BlockCapture(model.decoder.block) as capture:
                hooked=model(input_ids=ids,decoder_input_ids=decoder,output_hidden_states=True)
            states=capture.array(3,8)
    np.testing.assert_array_equal(plain.logits,hooked.logits)
    np.testing.assert_array_equal(states[0],hooked.decoder_hidden_states[1][0])
    assert states.shape==(2,3,8)
    assert all(not b._forward_hooks for b in model.decoder.block)


def test_hook_cleanup_even_on_failure():
    import torch
    blocks=[torch.nn.Identity()]
    with pytest.raises(RuntimeError):
        with BlockCapture(blocks):raise RuntimeError('stop')
    assert not blocks[0]._forward_hooks


def test_source_weighting_preserves_same_source_duplicate_rows():
    x=np.array([[0.,2],[1,1],[2,4],[4,2]])
    y=np.array([0.,3,1,7]);s=np.array(['a','a','b','b']);test=np.array([[3.,1]])
    a,fit=source_ridge(x,y,s,test)
    duplicated=np.array([0,1,0,1,2,3])
    b,other=source_ridge(x[duplicated],y[duplicated],s[duplicated],test)
    np.testing.assert_allclose(a,b)
    np.testing.assert_allclose(fit['mean'],other['mean'])


def test_full_12_rows_per_source_equals_prior_ridge_and_test_does_not_fit_scaler():
    rng=np.random.default_rng(16);x=rng.normal(size=(24,4));y=rng.normal(size=24);test=rng.normal(size=(5,4))
    a,fit=source_ridge(x,y,['a']*12+['b']*12,test)
    b,_=fixed_ridge(x,y,test)
    np.testing.assert_allclose(a,b,atol=1e-12)
    _,other=source_ridge(x,y,['a']*12+['b']*12,test+100)
    assert fit==other


def test_parity_stops_instead_of_loosening_tolerance():
    assert parity([1.,2.],[1.,2.],'same')['max_abs_error']==0
    with pytest.raises(AssertionError):parity([1.],[1.01],'bad')
