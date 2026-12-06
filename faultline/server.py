from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import Literal
from .core import generate, variants, render, validate, structured, raster_verify, FAMILIES, witness, render_coordinates
from .evaluate import call, available
from .experiment import export, batch, report, minimize
import os, base64, json, threading
from collections import defaultdict

web=Path(__file__).resolve().parent.parent/'web'
store=Path(os.getenv('FAULTLINE_HISTORY',str(Path.cwd()/'evidence'/'live-history.jsonl')))
recorded=defaultdict(list); reductions=defaultdict(list); lock=threading.RLock()
def key(s):return (s.seed,s.family,s.difficulty)
def load_history():
    if not store.exists():return
    for line in store.read_text(encoding='utf-8').splitlines():
        try:
            x=json.loads(line); k=tuple(x['key']); (reductions if x['kind']=='reduction' else recorded)[k].append(x['data'])
        except (ValueError,KeyError,TypeError):continue
load_history()
def persist(k,kind,row):
    with lock:
        store.parent.mkdir(parents=True,exist_ok=True)
        with store.open('a',encoding='utf-8') as f:f.write(json.dumps({'key':list(k),'kind':kind,'data':row})+'\n')
        (reductions if kind=='reduction' else recorded)[k].append(row)

app=FastAPI(title='FAULTLINE',version='0.3.0');app.mount('/static',StaticFiles(directory=web),name='static')
class Spec(BaseModel):
    seed:int=42; family:Literal['reachability','shortest_path','reachable_count','round_trip','link_resilience']='reachability'; difficulty:int=Field(default=2,ge=1,le=4)
class Evaluation(Spec):
    semantic:Literal['base','changed']='base'; layout:Literal['base','alternate']='base'; probe:Literal['image','structured','question_only']='image'
class Reduction(Evaluation):
    budget:int=Field(default=6,ge=2,le=12)
class Export(Spec):
    results:list[dict]=Field(default_factory=list)
def group(s):return generate(s.seed,s.family,s.difficulty)
def variant(g,s):return next(v for v in variants(g) if v['semantic']==s.semantic and v['layout']==s.layout)
def safe_error(e):
    status=getattr(getattr(e,'response',None),'status_code',None)
    return f'{type(e).__name__}'+(f' (HTTP {status})' if status else '')+' — check model ID, credentials, quota and network.'
@app.get('/')
def index():return FileResponse(web/'index.html')
@app.get('/api/status')
def status():return {'api_configured':available(),'provider':os.getenv('FAULTLINE_PROVIDER','openai'),'model':os.getenv('FAULTLINE_MODEL'),'note':'Configured means environment variables are present, not that credentials have been verified.'}
@app.post('/api/generate')
def get_group(s:Spec):
    g=group(s); records=[]
    for v in variants(g):
        png=render(g,v); raster_verify(g,v,png); records.append(dict(v,image='data:image/png;base64,'+base64.b64encode(png).decode(),structured=structured(g,v),witness=witness(g,v),coordinates=render_coordinates(g,v)))
    with lock:return {'group':g,'variants':records,'valid':validate(g),'results':list(recorded[key(s)]),'reductions':list(reductions[key(s)])}
@app.post('/api/evaluate')
def evaluate(s:Evaluation):
    g=group(s);v=variant(g,s)
    try:r=call(g,v,s.probe)
    except Exception as e:r={'task_id':v['id'],'probe':s.probe,'error':safe_error(e)}
    persist(key(s),'trial',r);return r
@app.post('/api/minimize')
def reduce_case(s:Reduction):
    try:
        g=group(s);r=minimize(g,s.semantic,s.layout,s.budget);png=render(g,r['variant']);raster_verify(g,r['variant'],png);r['image']='data:image/png;base64,'+base64.b64encode(png).decode();persist(key(s),'reduction',r);return r
    except Exception as e:raise HTTPException(502,safe_error(e))
@app.post('/api/export')
def download(s:Export):
    g=group(s)
    with lock: data=export([g],list(recorded[key(s)]),list(reductions[key(s)]))
    return Response(data,media_type='application/zip',headers={'Content-Disposition':'attachment; filename="faultline-experiment.zip"'})
@app.get('/api/dataset')
def dataset(seed:int=42,count:int=Query(15,ge=1,le=100),difficulty:int=Query(2,ge=1,le=4)):
    return Response(export(batch(seed,count,difficulty)),media_type='application/zip',headers={'Content-Disposition':'attachment; filename="faultline-dataset.zip"'})
@app.get('/api/history')
def history():
    with lock:
        items=[];all_rows=[]
        for k,rows in recorded.items():
            if not rows:continue
            summary=report(rows);all_rows.extend(rows);items.append({'seed':k[0],'family':k[1],'difficulty':k[2],'report':summary,'reductions':len(reductions[k])})
        return {'experiments':items,'report':report(all_rows)}
@app.get('/api/export-all')
def export_all():
    with lock:
        ks=sorted(set(recorded)|set(reductions));ks=[k for k in ks if recorded[k] or reductions[k]]
        if not ks:raise HTTPException(400,'No recorded experiments. Run live trials first.')
        groups=[generate(*k) for k in ks];rows=[r for k in ks for r in recorded[k]];red=[{'seed':k[0],'family':k[1],'difficulty':k[2],**r} for k in ks for r in reductions[k]]
        data=export(groups,rows,red)
    return Response(data,media_type='application/zip',headers={'Content-Disposition':'attachment; filename="faultline-live-evidence.zip"'})
@app.post('/api/report')
def summarize(rows:list[dict]):return report(rows)
