import json, io, zipfile, hashlib
from collections import defaultdict
from fastapi.testclient import TestClient
from faultline import server
from faultline.core import solve, independent_solve, generate, variants, render, raster_verify, witness
from faultline.experiment import report

def test_advanced_known_graphs():
    nodes=list('ABCD'); diamond=[('A','B'),('B','D'),('A','C'),('C','D')];cycle=[('A','B'),('B','D'),('D','C'),('C','A')]
    for f in (solve,independent_solve):
        assert f(nodes,diamond,'link_resilience','A','D')=='YES'
        assert f(nodes,diamond[:-1],'link_resilience','A','D')=='NO'
        assert f(nodes,cycle,'round_trip','A','D')=='YES'
        assert f(nodes,cycle[:-1],'round_trip','A','D')=='NO'
    for family in ('round_trip','link_resilience'):
        g=generate(42,family,3)
        for v in variants(g):
            assert raster_verify(g,v,render(g,v))
            w=witness(g,v)
            for path in (w['path'],w['return_path']):assert all((a,b) in v['edges'] for a,b in zip(path,path[1:]))

def test_server_persistence_and_export(tmp_path,monkeypatch):
    monkeypatch.setattr(server,'store',tmp_path/'history.jsonl');monkeypatch.setattr(server,'recorded',defaultdict(list));monkeypatch.setattr(server,'reductions',defaultdict(list))
    # Test double only; this data is written exclusively to the temporary test directory.
    def fake(g,v,p):return {'model':'test-double','task_id':v['id'],'probe':p,'parsed':v['answer'],'answer':v['answer'],'correct':True,'input_sha256':hashlib.sha256(render(g,v)).hexdigest()}
    monkeypatch.setattr(server,'call',fake)
    client=TestClient(server.app);s={'seed':42,'family':'link_resilience','difficulty':3}
    r=client.post('/api/generate',json=s);assert r.status_code==200;assert len(r.json()['variants'])==4
    for v in r.json()['variants']:
        e=client.post('/api/evaluate',json={**s,'semantic':v['semantic'],'layout':v['layout']});assert e.status_code==200 and e.json()['correct']
    assert client.post('/api/generate',json=s).json()['results'][-1]['model']=='test-double'
    assert len((tmp_path/'history.jsonl').read_text().splitlines())==4
    server.recorded.clear();server.load_history();assert len(server.recorded[(42,'link_resilience',3)])==4
    data=client.get('/api/export-all');assert data.status_code==200
    with zipfile.ZipFile(io.BytesIO(data.content)) as z:
        rows=[json.loads(x) for x in z.read('results.jsonl').splitlines()];assert len(rows)==4
        assert json.loads(z.read('report.json'))['models']['test-double']['joint_accuracy']==1
        assert len(json.loads(z.read('groups.json')))==1

def test_api_errors_are_not_scores(tmp_path,monkeypatch):
    monkeypatch.setattr(server,'store',tmp_path/'history.jsonl');monkeypatch.setattr(server,'recorded',defaultdict(list));monkeypatch.setattr(server,'reductions',defaultdict(list))
    def fail(*a):raise RuntimeError('SECRET_SHOULD_NOT_LEAK')
    monkeypatch.setattr(server,'call',fail);client=TestClient(server.app)
    r=client.post('/api/evaluate',json={}).json();assert 'correct' not in r and 'SECRET' not in str(r)
    assert client.get('/api/history').json()['report']['recorded_trials']==0
