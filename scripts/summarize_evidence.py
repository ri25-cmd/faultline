"""Summarize recorded API results from one or more FAULTLINE archives; no network calls."""
import argparse,json,zipfile,collections,pathlib,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
from faultline.experiment import report

def main():
    p=argparse.ArgumentParser();p.add_argument('archives',nargs='+');p.add_argument('--out',default='evidence/model-findings.md');a=p.parse_args()
    lines=['# FAULTLINE — Recorded model findings','', 'Descriptive results for the supplied synthetic tasks only. No claim of general industrial reliability. Invalid parsed answers count as incorrect; API errors are separate. Pair scores require both answers correct.','']; total=0
    for path in a.archives:
        with zipfile.ZipFile(path) as z:
            tasks={r['task_id']:r for r in map(json.loads,z.read('tasks.jsonl').splitlines())}; rows=list(map(json.loads,z.read('results.jsonl').splitlines()))
        valid=[r for r in rows if 'correct' in r]; total+=len(valid)
        lines += [f'## {pathlib.Path(path).name}', '',f'Successful model responses: {len(valid)}; API errors: {sum("error" in r for r in rows)}.','']
        if not valid: lines+=['No model results available; no performance claims can be made.',''];continue
        lines+=['| Model | Probe | Reasoning family | Correct / trials | Accuracy |','|---|---|---|---:|---:|']
        buckets=collections.defaultdict(list)
        for r in valid:buckets[(r['model'],r['probe'],tasks.get(r['task_id'],{}).get('family','unknown'))].append(r)
        for (m,pb,f),rs in sorted(buckets.items()):
            n=sum(bool(r['correct']) for r in rs);lines.append(f'| {m} | {pb} | {f} | {n}/{len(rs)} | {n/len(rs):.1%} |')
        lines+=['','### Matched-group metrics','', '```json',json.dumps(report(rows),indent=2),'```','','### Observed incorrect responses','']
        errors=[r for r in valid if not r['correct']]
        if not errors:lines+=['None observed in these trials. This does not establish perfect reliability.','']
        for r in errors[:10]:lines.append(f"- {r['task_id']} / {r['model']} / {r['probe']}: expected `{r['answer']}`, returned `{str(r.get('parsed'))}`. Reproduction not established by this single trial.")
        lines+=['','Interpretation: compare family and probe results above; small or unmatched samples are exploratory. Review actual image and response before attributing causes.','']
    if not total:lines+=['**BLOCKER: no actual model evidence. Track 2 model-evaluation requirement remains incomplete.**']
    out=pathlib.Path(a.out);out.parent.mkdir(parents=True,exist_ok=True);out.write_text('\n'.join(lines),encoding='utf-8');print(out);return 0 if total else 2
if __name__=='__main__':raise SystemExit(main())
