import argparse, pathlib, json
from .experiment import batch, export, evaluate_group, report
from .evaluate import available

def main():
    p=argparse.ArgumentParser(description='FAULTLINE — reproducible visual AI experiments'); sub=p.add_subparsers(dest='cmd',required=True)
    for cmd in ('generate','evaluate'):
        q=sub.add_parser(cmd);q.add_argument('--seed',type=int,default=42);q.add_argument('--count',type=int,default=12);q.add_argument('--difficulty',type=int,choices=range(1,5),default=2);q.add_argument('--out',default='faultline-dataset.zip');q.add_argument('--probes',default='image',help='image,structured,question_only (live evaluate only)')
    q=sub.add_parser('serve');q.add_argument('--port',type=int,default=8000);q.add_argument('--host',default='127.0.0.1')
    a=p.parse_args()
    if a.cmd=='serve':
        import uvicorn;uvicorn.run('faultline.server:app',host=a.host,port=a.port);return
    gs=batch(a.seed,a.count,a.difficulty);rs=[]
    if a.cmd=='evaluate':
        if not available():p.error('Set FAULTLINE_API_KEY and FAULTLINE_MODEL. No simulated evaluations.')
        probes=tuple(x.strip() for x in a.probes.split(','));assert set(probes)<= {'image','structured','question_only'}
        for g in gs:
            print('Evaluating',g['seed'],g['family'],flush=True);rs.extend(evaluate_group(g,probes))
    pathlib.Path(a.out).write_bytes(export(gs,rs));print(json.dumps({'groups':len(gs),'tasks':4*len(gs),'output':a.out,'report':report(rs)},indent=2))
if __name__=='__main__':main()
