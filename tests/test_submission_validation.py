"""Adversarial validation checks: corruptions must be rejected, not counted as data."""
from copy import deepcopy
import io
import pytest
from PIL import Image
from faultline.core import generate, validate, variants, render, raster_verify

@pytest.mark.parametrize('semantic', ['base','changed'])
def test_corrupt_answer(semantic):
    g=generate(42,'reachability',2)
    g[semantic+'_answer']='NO' if g[semantic+'_answer']=='YES' else 'YES'
    with pytest.raises(AssertionError): validate(g)

def test_noop_mutation_rejected():
    g=generate(42); g['changed_edges']=deepcopy(g['base_edges']); g['changed_answer']=g['base_answer']
    with pytest.raises(AssertionError): validate(g)

def test_duplicate_edge_rejected():
    g=generate(42); g['base_edges'].append(g['base_edges'][0])
    with pytest.raises(AssertionError): validate(g)

def test_blank_raster_rejected():
    g=generate(42); v=next(variants(g)); b=io.BytesIO(); Image.new('RGB',(1000,870),'white').save(b,format='PNG')
    with pytest.raises(AssertionError): raster_verify(g,v,b.getvalue())

def test_swapped_semantic_image_rejected():
    g=generate(42); original, _, changed, _=list(variants(g))
    with pytest.raises(AssertionError): raster_verify(g,changed,render(g,original))
