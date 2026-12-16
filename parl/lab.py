"""Deterministic toy research benchmarks. No remote calls, dependencies or submissions."""
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
import argparse, hashlib, json, random, time

ROOT = Path(__file__).resolve().parents[1]

def schedule(jobs, m, order):
    bins = [[] for _ in range(m)]
    loads = [0]*m
    for j in order:
        i=min(range(m),key=lambda i:(loads[i],i))
        bins[i].append(j); loads[i]+=jobs[j]
    return bins

def check_schedule(jobs,m,bins):
    if len(bins)!=m or sorted(j for b in bins for j in b)!=list(range(len(jobs))):
        raise ValueError('invalid assignment')
    return max(sum(jobs[j] for j in b) for b in bins)

def improve(jobs,m,bins):
    bins=[b[:] for b in bins]
    while True:
        loads=[sum(jobs[j] for j in b) for b in bins]
        score=lambda x: (max(x),sum(v*v for v in x))
        best=score(loads); move=None
        for a in range(m):
            for b in range(m):
                if a==b: continue
                for j in bins[a]:
                    x=loads[:]; x[a]-=jobs[j]; x[b]+=jobs[j]
                    if score(x)<best: best=score(x); move=(a,b,j,None)
                    for k in bins[b]:
                        x=loads[:]; x[a]+=jobs[k]-jobs[j]; x[b]+=jobs[j]-jobs[k]
                        if score(x)<best: best=score(x); move=(a,b,j,k)
        if move is None: return bins
        a,b,j,k=move; bins[a].remove(j); bins[b].append(j)
        if k is not None: bins[b].remove(k); bins[a].append(k)

def exact_opt(jobs,m):
    vals=sorted(jobs,reverse=True); loads=[0]*m
    best=check_schedule(vals,m,schedule(vals,m,range(len(vals))))
    lower=max(max(vals), (sum(vals)+m-1)//m)
    def dfs(i):
        nonlocal best
        if best==lower: return
        if i==len(vals): best=min(best,max(loads)); return
        seen=set()
        for b in range(m):
            if loads[b] in seen: continue
            seen.add(loads[b])
            if loads[b]+vals[i]>=best: continue
            loads[b]+=vals[i]; dfs(i+1); loads[b]-=vals[i]
    dfs(0); return best

def binary_chain(n):
    seq=[1]
    for bit in bin(n)[3:]:
        seq.append(2*seq[-1])
        if bit=='1': seq.append(seq[-1]+1)
    return seq

def shortest_chain(n):
    if n<1 or n>64: raise ValueError('toy range 1..64')
    q=deque([(1,)])
    while q:
        c=q.popleft()
        if c[-1]==n: return list(c)
        nxt={a+b for a in c for b in c if c[-1]<a+b<=n}
        q.extend(c+(x,) for x in sorted(nxt,reverse=True))
    raise AssertionError('unreachable')

def check_chain(n,c):
    if not c or c[0]!=1 or c[-1]!=n: raise ValueError('endpoints')
    for i in range(1,len(c)):
        if c[i]<=c[i-1] or not any(a+b==c[i] for a in c[:i] for b in c[:i]):
            raise ValueError('invalid chain')
    return len(c)-1

def run(seed=698):
    rng=random.Random(seed); rows=[]; start=time.monotonic()
    for i in range(40):
        m=rng.randint(2,4); jobs=[rng.randint(1,40) for _ in range(rng.randint(6,10))]
        baseline=schedule(jobs,m,sorted(range(len(jobs)),key=lambda j:-jobs[j]))
        cand=improve(jobs,m,baseline)
        b=check_schedule(jobs,m,baseline); c=check_schedule(jobs,m,cand); opt=exact_opt(jobs,m)
        assert opt<=c<=b
        rows.append(dict(instance=i,jobs=jobs,machines=m,baseline=b,candidate=c,optimum=opt,assignment=cand))
    chains=[]
    for n in range(1,33):
        b=check_chain(n,binary_chain(n)); chain=shortest_chain(n); c=check_chain(n,chain)
        assert c<=b
        chains.append(dict(target=n,baseline=b,candidate=c,chain=chain))
    return {'kind':'synthetic_local_benchmarks_not_competition_scores','seed':seed,
      'scheduling':{'instances':len(rows),'baseline_sum':sum(r['baseline'] for r in rows),'candidate_sum':sum(r['candidate'] for r in rows),'optimal_count':sum(r['candidate']==r['optimum'] for r in rows),'improved_count':sum(r['candidate']<r['baseline'] for r in rows),'rows':rows},
      'addition_chains':{'instances':len(chains),'baseline_sum':sum(r['baseline'] for r in chains),'candidate_sum':sum(r['candidate'] for r in chains),'improved_count':sum(r['candidate']<r['baseline'] for r in chains),'rows':chains},'elapsed_seconds':round(time.monotonic()-start,3)}

def main():
    p=argparse.ArgumentParser(); p.add_argument('--seed',type=int,default=698); p.add_argument('--out',type=Path,default=ROOT/'results'); a=p.parse_args()
    report=run(a.seed); code_hash=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    report.update(code_sha256=code_hash,created_utc=datetime.now(timezone.utc).isoformat())
    a.out.mkdir(parents=True,exist_ok=True); path=a.out/f'baseline-{a.seed}-{code_hash[:12]}.json'
    if not path.exists():
        tmp=path.with_suffix('.tmp'); tmp.write_text(json.dumps(report,indent=2)+'\n'); tmp.replace(path)
    else: report=json.loads(path.read_text())
    print(json.dumps({k:({x:y for x,y in v.items() if x!='rows'} if isinstance(v,dict) else v) for k,v in report.items()},indent=2))

if __name__=='__main__': main()
