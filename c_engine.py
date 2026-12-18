"""Validated JSON-to-C bridge. C owns scoring, sorting, search and graph decisions."""
import json, math, subprocess, re
from build import build

def number(x,lo,hi):
    if isinstance(x,bool) or not isinstance(x,(float,int)) or not math.isfinite(x) or not lo<=x<=hi:raise ValueError('Invalid numeric input')
    return x

def integer(x,lo,hi):
    number(x,lo,hi)
    if int(x)!=x:raise ValueError('Integer required')
    return int(x)

def graph(d):
    nodes=d['nodes']; edges=d['edges'];blocked=set(d.get('blocked',[]))
    n=integer(nodes,1,2048)
    if len(edges)>16384:raise ValueError('Too many road edges')
    rows=[]
    for e in edges:
        u=integer(e['u'],0,n-1);v=integer(e['v'],0,n-1);w=number(e['len'],0,100000)
        if e['seg'] not in blocked:rows.append(f'{u} {v} {w}')
    return [f'{n} {len(rows)}',*rows],n

def key(value):
    value=str(value)
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,95}',value):raise ValueError('Incident IDs must use letters, digits, underscores or hyphens')
    return value

def run(d):
    op=d['op'];lines=[]
    if op=='rank':
        items=d['incidents']
        if len(items)>2048:raise ValueError('Maximum 2048 incidents')
        lines=['RANK',str(len(items))]
        for i,r in enumerate(items):
            sev=number(r['severity'],0,5);people=number(r['people'],0,10000);sources=integer(r['sources'],0,10000)
            lines.append(f'{i} {key(r.get("id",i))} {sev} {people} {sources} {int(bool(r.get("verified")))} {int(bool(r.get("imageEvidence")))}')
        lines.append(key(d.get('target',-1)))
    elif op in ('route','select'):
        rows,n=graph(d);lines=[op.upper(),*rows]
        end=integer(d['end'],0,n-1)
        if op=='route':lines.append(f'{integer(d["start"],0,n-1)} {end}')
        else:
            resources=d['resources']
            if len(resources)>2048:raise ValueError('Too many resources')
            lines.append(f'{end} {len(resources)}')
            for i,r in enumerate(resources):lines.append(f'{i} {integer(r["node"],0,n-1)}')
    elif op=='stations':
        lines=['STATIONS',f'{integer(d["nodes"],1,2048)} {integer(d["count"],0,2048)}']
    elif op=='history':
        n=integer(d['count'],0,2048);lines=['HISTORY',str(n),' '.join(map(str,range(n)))]
    else:raise ValueError('Unknown C operation')
    result=subprocess.run([str(build())],input='\n'.join(lines)+'\n',text=True,capture_output=True,timeout=10,check=True)
    return json.loads(result.stdout)
