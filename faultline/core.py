from __future__ import annotations
import random, json, hashlib, io
from collections import deque
from PIL import Image, ImageDraw, ImageFont

FAMILIES=('reachability','shortest_path','reachable_count','round_trip','link_resilience')
BINARY_FAMILIES=('reachability','round_trip','link_resilience')
LAYOUTS=('base','alternate')

def neighbors(edges, nodes):
    adj={n:[] for n in nodes}
    for a,b in edges: adj[a].append(b)
    return adj

def distances(nodes,edges,source):
    adj=neighbors(edges,nodes); d={source:0}; q=deque([source])
    while q:
        a=q.popleft()
        for b in adj[a]:
            if b not in d: d[b]=d[a]+1; q.append(b)
    return d

def solve(nodes,edges,family,source,target):
    d=distances(nodes,edges,source)
    if family=='reachability': return 'YES' if target in d else 'NO'
    if family=='shortest_path': return str(d.get(target,-1))
    if family=='reachable_count': return str(len(d)-1)
    if family=='round_trip': return 'YES' if target in d and source in distances(nodes,edges,target) else 'NO'
    if family=='link_resilience': return 'YES' if target in d and all(target in distances(nodes,[e for e in edges if tuple(e)!=tuple(removed)],source) for removed in edges) else 'NO'
    raise ValueError(family)

def independent_solve(nodes,edges,family,source,target):
    # Floyd-Warshall; independent algorithm and representation from BFS.
    n=len(nodes); ix={v:i for i,v in enumerate(nodes)}; inf=10**6
    m=[[0 if i==j else inf for j in range(n)] for i in range(n)]
    for a,b in edges:m[ix[a]][ix[b]]=1
    for k in range(n):
        for i in range(n):
            for j in range(n):m[i][j]=min(m[i][j],m[i][k]+m[k][j])
    row=m[ix[source]]; x=row[ix[target]]
    if family=='round_trip': return 'YES' if x<inf and m[ix[target]][ix[source]]<inf else 'NO'
    if family=='link_resilience':
        # Independently compute reachability after each possible edge removal using transitive closure.
        if x>=inf:return 'NO'
        for removed in edges:
            r=[{i} for i in range(n)]
            for a,b in edges:
                if tuple((a,b))!=tuple(removed):r[ix[a]].add(ix[b])
            for k in range(n):
                for i in range(n):
                    if k in r[i]:r[i].update(r[k])
            if ix[target] not in r[ix[source]]:return 'NO'
        return 'YES'
    return ('YES' if x<inf else 'NO') if family=='reachability' else (str(x if x<inf else -1) if family=='shortest_path' else str(sum(v<inf for v in row)-1))

def question(family,s,t):
    if family=='reachability':return f'Can a signal starting at {s} reach {t} by following the arrows? Answer YES or NO.'
    if family=='round_trip':return f'Can a signal travel from {s} to {t} and then return to {s}, following arrows in both directions of the journey? Answer YES or NO.'
    if family=='link_resilience':return f'Can a signal from {s} still reach {t} after any one directed link is removed? Answer YES only if a route remains for every possible single-link removal; otherwise NO.'
    if family=='shortest_path':return f'What is the fewest number of directed links needed to travel from {s} to {t}? Answer an integer, or -1 if unreachable.'
    return f'How many distinct other units can a signal starting at {s} reach by following arrows? Exclude {s}. Answer an integer.'

def generate(seed:int, family='reachability', difficulty=2):
    if family not in FAMILIES or not 1<=difficulty<=4: raise ValueError('Invalid family or difficulty')
    rng=random.Random(seed); side=difficulty+1; n=side*side
    nodes=list('ABCDEFGHIJKLMNOPQRSTUVWXY'[:n]); rng.shuffle(nodes)
    pos={v:[i%side,i//side] for i,v in enumerate(nodes)}
    possible=[]
    for i,a in enumerate(nodes):
        for j in (i+1,i+side):
            if j<n and (j==i+side or i//side==j//side):possible.append((a,nodes[j]))
    for attempt in range(500):
        edges=[]
        for a,b in possible:
            if rng.random()<.74:edges.append((a,b) if rng.random()<.5 else (b,a))
        if not edges:continue
        s,t=rng.sample(nodes,2)
        base=solve(nodes,edges,family,s,t)
        mutations=[]
        for a,b in edges:mutations.extend([(a,b,'remove'),(a,b,'reverse')])
        used={frozenset(e) for e in edges}
        for a,b in possible:
            if frozenset((a,b)) not in used:mutations.extend([(a,b,'add'),(b,a,'add')])
        rng.shuffle(mutations)
        for a,b,op in mutations:
            changed=[e for e in edges if e!=(a,b)] if op in ('remove','reverse') else list(edges)
            if op=='reverse':changed.append((b,a))
            if op=='add':changed.append((a,b))
            new=solve(nodes,changed,family,s,t)
            if new==base:continue
            # Avoid an empty diagram and trivial zero-length base; keep task clear.
            if not changed:continue
            group={'schema_version':1,'seed':seed,'family':family,'difficulty':difficulty,'nodes':sorted(nodes),'positions':pos,'source':s,'target':t,'question':question(family,s,t),'mutation':{'operation':op,'from':a,'to':b},'base_edges':sorted(edges),'changed_edges':sorted(changed),'base_answer':base,'changed_answer':new}
            validate(group);return group
    raise RuntimeError('Could not construct a semantic pair')

def variants(g):
    for semantic in ('base','changed'):
        for layout in LAYOUTS:
            yield {'id':f"{g['seed']}-{g['family']}-d{g['difficulty']}-{semantic}-{layout}",'semantic':semantic,'layout':layout,'edges':g[f'{semantic}_edges'],'answer':g[f'{semantic}_answer']}

def validate(g):
    nodes=g['nodes']; p=g['positions']; s=g['source']; t=g['target']; f=g['family']
    assert set(nodes)==set(p) and len(set(map(tuple,p.values())))==len(nodes)
    assert s!=t and s in nodes and t in nodes
    for name in ('base','changed'):
        edges=g[f'{name}_edges']; assert len({frozenset(e) for e in edges})==len(edges)
        for a,b in edges:
            assert a in p and b in p and sum(abs(x-y) for x,y in zip(p[a],p[b]))==1
        assert solve(nodes,edges,f,s,t)==independent_solve(nodes,edges,f,s,t)==g[f'{name}_answer']
    assert g['base_answer']!=g['changed_answer']
    a,b,op=(g['mutation'][k] for k in ('from','to','operation'))
    e=set(map(tuple,g['base_edges'])); expected=set(e)
    if op in ('remove','reverse'):expected.remove((a,b))
    if op=='reverse':expected.add((b,a))
    if op=='add':expected.add((a,b))
    assert expected==set(map(tuple,g['changed_edges']))
    return True

def font(sz,bold=False):
    for name in (('DejaVuSans-Bold.ttf','arialbd.ttf') if bold else ('DejaVuSans.ttf','arial.ttf')):
        try:return ImageFont.truetype(name,sz)
        except OSError:pass
    return ImageFont.load_default()

def render_coordinates(g,v):
    """Known geometric anchors. Older task families preserve their original pixels."""
    alt=v['layout']=='alternate';side=g['difficulty']+1
    step=min(150,620//(side-1));span=step*(side-1);ox=(1000-span)//2;oy=150+(590-span)//2
    xs=[ox+i*step for i in range(side)];ys=[oy+i*step for i in range(side)]
    if alt and g['family'] in ('round_trip','link_resilience') and side>=3:
        rng=random.Random(g['seed']+31729)
        # Change spacing without changing the graph or creating crossings/overlap.
        for k in range(1,side-1):
            xs[k]+=rng.choice([-24,-18,18,24]);ys[k]+=rng.choice([-24,-18,18,24])
    xy={}
    for n,(x,y) in g['positions'].items():
        if alt:x,y=side-1-y,x
        xy[n]=(xs[x],ys[y])
    return xy

def render(g,v):
    # Neutral input images: never include the ground truth, mutation or witness.
    alt=v['layout']=='alternate';W=1000;H=870
    bg='#fbfaf6' if alt else '#ffffff';ink='#29354b' if alt else '#182e3e'
    im=Image.new('RGB',(W,H),bg);d=ImageDraw.Draw(im);xy=render_coordinates(g,v)
    advanced=g['family'] in ('round_trip','link_resilience')
    d.text((42,34),'SIGNAL ROUTING SCHEMATIC' if advanced else 'DIRECTED SIGNAL NETWORK',font=font(31,True),fill=ink)
    d.text((42,80),'Follow arrowheads. Only drawn links exist.',font=font(20),fill=ink)
    r=25
    for a,b in v['edges']:
        x,y=xy[a];u,w=xy[b];dist=abs(u-x)+abs(w-y);dx=(u-x)/dist;dy=(w-y)/dist
        start=(x+dx*r,y+dy*r);end=(u-dx*(r+4),w-dy*(r+4));d.line([start,end],fill=ink,width=4 if alt else 5)
        ax,ay=end;l=16;h=8;d.polygon([(ax,ay),(ax-dx*l-dy*h,ay-dy*l+dx*h),(ax-dx*l+dy*h,ay-dy*l-dx*h)],fill=ink)
    for n,(x,y) in xy.items():
        rect=(x-r,y-r,x+r,y+r)
        if alt:d.rounded_rectangle(rect,radius=5,fill=bg,outline=ink,width=3)
        else:d.ellipse(rect,fill=bg,outline=ink,width=3)
        d.text((x,y),n,font=font(23,True),fill=ink,anchor='mm')
    d.line((42,785,958,785),fill='#a0a8ad',width=1)
    d.text((42,806),'Legend: labeled shape = unit; arrow = one-way signal link.',font=font(19),fill=ink)
    out=io.BytesIO();im.save(out,format='PNG');return out.getvalue()

def fingerprint(data):return hashlib.sha256(data).hexdigest()

def structured(g,v):
    return 'Units: '+', '.join(g['nodes'])+'\nDirected links: '+', '.join(f'{a} -> {b}' for a,b in v['edges'])

def raster_verify(g,v,png):
    """Recover links from raster samples using known grid anchors, not expected edge list.
    This is a renderer integrity test, not a general diagram parser or human validation.
    """
    im=Image.open(io.BytesIO(png)).convert('RGB');pos=render_coordinates(g,v)
    def dark(x,y):return max(im.getpixel((round(x),round(y))))<125
    found=[]
    for a,(x,y) in pos.items():
        for b,(u,w) in pos.items():
            if sum(abs(i-j) for i,j in zip(g['positions'][a],g['positions'][b]))!=1:continue
            dist=abs(x-u)+abs(y-w);dx=(u-x)/dist;dy=(w-y)/dist
            if dark((x+u)/2,(y+w)/2) and dark(u-dx*41-dy*5,w-dy*41+dx*5) and dark(u-dx*41+dy*5,w-dy*41-dx*5):
                found.append((a,b))
    assert sorted(found)==sorted(map(tuple,v['edges'])),f'Raster topology mismatch: {v["id"]}'
    assert independent_solve(g['nodes'],found,g['family'],g['source'],g['target'])==v['answer']
    return True


def witness(g,v):
    """Deterministic evidence for display only; never included in model input."""
    nodes=g['nodes']; edges=v['edges']; source=g['source']; target=g['target']
    def path(s,t,links):
        adj=neighbors(links,nodes); prev={s:None}; q=deque([s])
        while q:
            a=q.popleft()
            if a==t:
                out=[]
                while a is not None:out.append(a);a=prev[a]
                return list(reversed(out))
            for b in adj[a]:
                if b not in prev:prev[b]=a;q.append(b)
        return []
    forward=path(source,target,edges); back=path(target,source,edges) if g['family']=='round_trip' else []
    reachable=sorted(distances(nodes,edges,source)); critical=[]
    if g['family']=='link_resilience' and forward:
        for e in edges:
            if not path(source,target,[x for x in edges if tuple(x)!=tuple(e)]):critical.append(e)
    return {'path':forward,'return_path':back,'reachable':reachable,'critical_links':critical}
