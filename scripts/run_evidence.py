"""Run a small real evaluation and preserve the archive after each matched group.
Run from project root: python scripts/run_evidence.py --count 3 --difficulty 3
No API key is written to output. A failed API call is not a model answer.
"""
import argparse, json, sys, pathlib, os, time
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from faultline.experiment import batch, export, report, evaluate_group
from faultline.evaluate import available, call
from faultline.core import variants

def main():
    p=argparse.ArgumentParser(); p.add_argument('--seed',type=int,default=100);p.add_argument('--count',type=int,default=3);p.add_argument('--difficulty',type=int,choices=range(1,5),default=3);p.add_argument('--probes',default='image');p.add_argument('--out',default='evidence/live-evaluation.zip');a=p.parse_args()
    if not available():p.error('Configure FAULTLINE_API_KEY and FAULTLINE_MODEL in this terminal first.')
    probes=tuple(a.probes.split(','))
    if not probes or not set(probes)<={'image','structured','question_only'}:p.error('Invalid probe selection')
    out=pathlib.Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
    groups=batch(a.seed,a.count,a.difficulty); done=[]; results=[]
    def safe_call(g,v,probe):
        try:return call(g,v,probe)
        except Exception as e:
            # Do not persist potentially sensitive request URLs or exception messages.
            return {'task_id':v['id'],'probe':probe,'error':type(e).__name__,'http_status':getattr(getattr(e,'response',None),'status_code',None)}
    for g in groups:
        print(f"Evaluating seed {g['seed']} / {g['family']}",flush=True)
        rows=evaluate_group(g,probes,evaluator=safe_call);done.append(g);results.extend(rows)
        tmp=out.with_suffix('.tmp');tmp.write_bytes(export(done,results));tmp.replace(out)
        print(json.dumps(report(results),indent=2),flush=True)
        if not any('correct' in r for r in rows):
            print('No successful responses in this group. Stopping to avoid wasting calls. Check credentials, quota, model and endpoint.',file=sys.stderr);return 2
    print(f'Saved actual experiment evidence: {out}');return 0
if __name__=='__main__':raise SystemExit(main())
