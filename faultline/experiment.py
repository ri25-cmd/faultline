"""Reproducible experiments, bounded failure minimization, and dataset packaging."""
from __future__ import annotations
import io, json, zipfile, math
from .core import generate, variants, validate, render, fingerprint, solve, independent_solve, structured, FAMILIES, raster_verify
from .evaluate import call

def export(groups,results=None,reductions=None):
    results=results or []; reductions=reductions or []; out=io.BytesIO(); rows=[]
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for g in groups:
            validate(g)
            for v in variants(g):
                png=render(g,v); raster_verify(g,v,png); path=f"images/{v['id']}.png"; z.writestr(path,png)
                rows.append({'schema_version':1, 'task_id':v['id'],'seed':g['seed'],'family':g['family'],'difficulty':g['difficulty'],'semantic':v['semantic'],'layout':v['layout'],'question':g['question'],'answer':v['answer'],'image':path,'sha256':fingerprint(png),'nodes':g['nodes'],'edges':v['edges'],'positions':g['positions'],'source':g['source'],'target':g['target'],'mutation':g['mutation'],'validation':{'bfs_floyd_warshall_agree':True,'semantic_pair_changes_answer':True,'topology_geometry_checks':True,'raster_arrow_recovery':True}})
        z.writestr('tasks.jsonl','\n'.join(json.dumps(r,sort_keys=True) for r in rows)+'\n')
        z.writestr('groups.json',json.dumps(groups,indent=2));z.writestr('results.jsonl','\n'.join(json.dumps(r,sort_keys=True) for r in results))
        z.writestr('reductions.json',json.dumps(reductions,indent=2));z.writestr('report.json',json.dumps(report(results),indent=2));z.writestr('README.txt','FAULTLINE generated evaluation dataset. Answers computed independently of evaluated models. Results are empty when no live evaluations ran. Images are simplified directed signal networks, not engineering-certified drawings. See groups.json and tasks.jsonl for reproduction metadata.\n')
    return out.getvalue()

def report(results):
    # Compare matched quadruplets only when all four valid, unique image responses exist.
    valid=[r for r in results if 'correct' in r]; out={}
    for model in sorted({r['model'] for r in valid}):
        all_model=[r for r in valid if r['model']==model]; imgs=[r for r in all_model if r['probe']=='image']; pairs={}
        for r in imgs:
            stem,sem,layout=r['task_id'].rsplit('-',2); pairs.setdefault(stem,{})[(sem,layout)]=r
        complete=[p for p in pairs.values() if len(p)==4]
        def mean(v):return sum(v)/len(v) if v else None
        def correct(p,key):return bool(p[key]['correct'])
        sens=[correct(p,('base',l)) and correct(p,('changed',l)) for p in complete for l in ('base','alternate')]
        inv=[correct(p,(s,'base')) and correct(p,(s,'alternate')) for p in complete for s in ('base','changed')]
        joint=[all(r['correct'] for r in p.values()) for p in complete]
        baselines={}
        for probe in ('structured','question_only'):
            rows=[r for r in all_model if r['probe']==probe];baselines[probe]={'n':len(rows),'accuracy':mean([r['correct'] for r in rows])}
        breakdown={}
        for r in imgs:
            stem=r['task_id'].rsplit('-',2)[0]; parts=stem.rsplit('-',2)
            if len(parts)!=3:continue
            family,level=parts[-2:]; key=f'{family}/{level}'
            breakdown.setdefault(key,[]).append(bool(r['correct']))
        out[model]={'by_family_difficulty':{k:{'n':len(rs),'accuracy':mean(rs),'correct':sum(rs)} for k,rs in sorted(breakdown.items())},'image_trials':len(imgs),'accuracy':mean([r['correct'] for r in imgs]),'complete_quadruplets':len(complete),'semantic_pair_accuracy':mean(sens),'layout_pair_accuracy':mean(inv),'joint_accuracy':mean(joint),'invalid_responses':sum(r.get('parsed') is None for r in imgs),'baselines':baselines}
    return {'models':out,'recorded_trials':len(valid),'errors':sum('error' in r for r in results),'note':'Pair metrics require both answers correct, not just changed/preserved. Repeated trials should be analyzed separately; this summary uses last record for a matched variant. Structured-input differences are diagnostic evidence, not proof of internal model cognition.'}

def batch(start=1,count=12,difficulty=2):
    if not 1<=count<=200:raise ValueError('count must be 1–200')
    return [generate(start+i,FAMILIES[i%len(FAMILIES)],difficulty) for i in range(count)]

def evaluate_group(g, probes=('image',), evaluator=call):
    validate(g);result=[]
    for v in variants(g):
        for probe in probes:
            try:result.append(evaluator(g,v,probe))
            except Exception as e:result.append({'task_id':v['id'],'probe':probe,'error':type(e).__name__,'http_status':getattr(getattr(e,'response',None),'status_code',None)})
    return result

def minimize(g,semantic,layout,budget=6,evaluator=call):
    """Greedy edge deletion with exact same answer; re-evaluate observed failures.
    This returns a locally reduced case, not a proof of global minimality.
    """
    if semantic not in ('base','changed') or layout not in ('base','alternate'):raise ValueError('bad variant')
    if not 2<=budget<=12:raise ValueError('budget must be 2–12')
    v=next(v for v in variants(g) if v['semantic']==semantic and v['layout']==layout); base_id=v['id']; trace=[]
    original=evaluator(g,v,'image');trace.append(original)
    if original.get('correct') or original.get('parsed') is None:return {'status':'no_valid_failure','variant':v,'trace':trace,'calls':1}
    # Require the original failure to reproduce before reduction.
    repeat=evaluator(g,v,'image');trace.append(repeat)
    if repeat.get('correct') or repeat.get('parsed')!=original.get('parsed'):return {'status':'not_reproduced','variant':v,'trace':trace,'calls':2}
    current=dict(v); tested=0
    for edge in list(current['edges']):
        # Keep final call available for reproducibility of reduced candidate.
        if len(trace)>=budget-1:break
        candidate=[e for e in current['edges'] if e!=edge]
        if not candidate:continue
        ans=solve(g['nodes'],candidate,g['family'],g['source'],g['target']);check=independent_solve(g['nodes'],candidate,g['family'],g['source'],g['target'])
        if ans!=v['answer'] or check!=ans:continue
        tested+=1; cv={**current,'edges':candidate,'id':base_id+'-reduction-'+str(tested)}
        res=evaluator(g,cv,'image');trace.append({**res,'candidate_edges':candidate,'removed_edge':edge})
        if not res.get('correct') and res.get('parsed')==original.get('parsed'):current=cv
    status='reproduced_original'
    if current['edges']!=v['edges']:
        res=evaluator(g,current,'image');trace.append(res)
        status='reduced_and_reproduced' if not res.get('correct') and res.get('parsed')==original.get('parsed') else 'reduction_not_reproduced'
    return {'status':status,'variant':current,'original_edge_count':len(v['edges']),'final_edge_count':len(current['edges']),'trace':trace,'calls':len(trace),'note':'Greedy edge-only reduction; original labels and grid are retained. No guarantee of globally minimal failure.'}
