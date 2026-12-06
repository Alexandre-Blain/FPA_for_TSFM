"""Observational decoder hooks and source-balanced, fixed linear probes."""
from __future__ import annotations
import numpy as np


class BlockCapture:
    """Copy every full decoder-block output without returning a replacement."""
    def __init__(self, blocks):
        self.blocks=list(blocks);self.handles=[];self.values={};self.calls={}

    def __enter__(self):
        for i, block in enumerate(self.blocks):
            def hook(module, inputs, output, index=i):
                self.calls[index]=self.calls.get(index,0)+1
                self.values[index]=output[0].detach().cpu().clone()
            self.handles.append(block.register_forward_hook(hook))
        return self

    def __exit__(self, *args):
        for handle in self.handles:handle.remove()

    def array(self, sequence_length, width):
        if set(self.values)!=set(range(len(self.blocks))) or any(self.calls.get(i)!=1 for i in range(len(self.blocks))):
            raise ValueError('Each predefined block must be captured exactly once')
        x=np.stack([self.values[i].numpy() for i in range(len(self.blocks))])
        if x.shape!=(len(self.blocks),1,sequence_length,width) or not np.isfinite(x).all():
            raise ValueError('Incomplete block capture or unexpected shape')
        return x[:,0].copy()


def parity(a,b,label,atol=3e-5,rtol=3e-5):
    x,y=map(lambda z:np.asarray(z,float),(a,b))
    if x.shape!=y.shape or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError('Invalid parity arrays: '+label)
    np.testing.assert_allclose(x,y,atol=atol,rtol=rtol,err_msg=label)
    return {'label':label,'max_abs_error':float(np.max(abs(x-y))), 'atol':atol,'rtol':rtol}


def source_ridge(train_x, train_y, train_sources, test_x, penalty=1.):
    """Equal source weights; total weight12/source, fixed across ablations.

    Full-pool fitting equals the existing ridge1 probe (12 rows/source).
    No outcome/test-fitted feature transforms or clipping are used.
    """
    x,y,test=map(lambda z:np.asarray(z,float),(train_x,train_y,test_x))
    sources=np.asarray(train_sources)
    if x.ndim!=2 or test.ndim!=2 or x.shape[1]!=test.shape[1] or y.shape!=(len(x),) or sources.shape!=y.shape or penalty<=0:
        raise ValueError('Compatible arrays/sources and positive penalty required')
    if not all(np.isfinite(z).all() for z in (x,y,test)):
        raise ValueError('Finite inputs required')
    counts={s:int(np.sum(sources==s)) for s in np.unique(sources)}
    weight=np.array([12./counts[s] for s in sources]);total=weight.sum()
    mean=np.sum(x*weight[:,None],axis=0)/total
    scale=np.sqrt(np.sum((x-mean)**2*weight[:,None],axis=0)/total)
    scale=np.where(scale>1e-12,scale,1.)
    z,t=(x-mean)/scale,(test-mean)/scale
    center=float(weight@y/total)
    coef=np.linalg.solve(z.T@(z*weight[:,None])+penalty*np.eye(x.shape[1]),z.T@(weight*(y-center)))
    return center+t@coef,dict(mean=mean.tolist(),scale=scale.tolist(),coef=coef.tolist(),intercept=center,
                            penalty=penalty,source_counts=counts,total_weight=float(total))
