import io, json, zipfile
from PIL import Image
import pytest
from faultline.core import generate, variants, render, validate, solve, independent_solve, FAMILIES, raster_verify
from faultline.experiment import batch, export, report, minimize
from faultline.evaluate import normalize

@pytest.mark.parametrize('family',FAMILIES)
@pytest.mark.parametrize('difficulty',range(1,5))
def test_many_seeds(family,difficulty):
    for seed in range(20):
        g=generate(seed,family,difficulty); assert validate(g); assert g==generate(seed,family,difficulty)
        vs=list(variants(g)); assert len({v['id'] for v in vs})==4
        assert vs[0]['answer']==vs[1]['answer'] and vs[2]['answer']==vs[3]['answer'] and vs[0]['answer']!=vs[2]['answer']

@pytest.mark.parametrize('family',FAMILIES)
def test_render(family):
    g=generate(42,family,4); imgs=[render(g,v) for v in variants(g)]; assert len(set(imgs))==4
    for png in imgs:
        im=Image.open(io.BytesIO(png)); im.verify(); assert im.size==(1000,870)
    assert imgs[0]==render(g,next(variants(g)))

def test_known_answers():
    nodes=['A','B','C','D']; edges=[('A','B'),('B','C')]
    for func in (solve,independent_solve):
        assert func(nodes,edges,'reachability','A','C')=='YES'
        assert func(nodes,edges,'reachability','C','A')=='NO'
        assert func(nodes,edges,'shortest_path','A','C')=='2'
        assert func(nodes,edges,'shortest_path','A','D')=='-1'
        assert func(nodes,edges,'reachable_count','A','B')=='2'

def test_export():
    gs=batch(42,3,2); z=zipfile.ZipFile(io.BytesIO(export(gs))); rows=[json.loads(x) for x in z.read('tasks.jsonl').splitlines()]
    assert len(rows)==12; assert z.read('results.jsonl')==b''; assert json.loads(z.read('report.json'))['recorded_trials']==0
    for row in rows:
        import hashlib
        assert hashlib.sha256(z.read(row['image'])).hexdigest()==row['sha256']

def test_parser():
    assert normalize(' YES. ','reachability')=='YES'; assert normalize('YES because A connects','reachability') is None
    assert normalize('-1','shortest_path')=='-1'; assert normalize('3 or 4','shortest_path') is None

def test_report():
    g=generate(42); rows=[{'model':'unit-test-only','probe':'image','task_id':v['id'],'correct':True,'parsed':v['answer']} for v in variants(g)]
    s=report(rows)['models']['unit-test-only']; assert s['joint_accuracy']==1 and s['complete_quadruplets']==1
    assert report(rows[:2])['models']['unit-test-only']['joint_accuracy'] is None

def test_minimize_budget():
    # Test doubles exercise algorithm only. Never exported as real model responses.
    g=generate(42,'reachability',3)
    def mock(g,v,p):return {'parsed':'NO' if v['answer']=='YES' else 'YES','correct':False,'task_id':v['id'],'probe':p,'model':'unit-test-only'}
    r=minimize(g,'base','base',budget=6,evaluator=mock)
    assert r['calls']<=6 and r['status'] in ('reduced_and_reproduced','reproduced_original')
    assert solve(g['nodes'],r['variant']['edges'],g['family'],g['source'],g['target'])==g['base_answer']

@pytest.mark.parametrize('family',FAMILIES)
@pytest.mark.parametrize('difficulty',range(1,5))
def test_raster_integrity(family,difficulty):
    for seed in range(4):
        g=generate(seed,family,difficulty)
        for v in variants(g):assert raster_verify(g,v,render(g,v))

def test_raster_rejects_wrong_image():
    g=generate(42); a,b,c,d=list(variants(g))
    with pytest.raises(AssertionError):raster_verify(g,c,render(g,a))
