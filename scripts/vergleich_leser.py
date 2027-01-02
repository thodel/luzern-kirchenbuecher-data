"""Compare the test reading (vergleich/argon_taufen.jsonl) with the existing reading and with the second book. Agreement, not accuracy: there is no checked transcript.
usage: vergleich_leser.py <kallnach repo> [-v]"""
import collections,datetime,json,re,sys,unicodedata
from pathlib import Path
from names import fsim,ssim,sur
H=Path(__file__).parent.parent; K=Path(sys.argv[1]); V='-v' in sys.argv; F=('kind','vater','mutter','pate','patin')
def glatt(s):       # spelling habits of the hand, not readings: ů ü u, æ ä, final j, Rodolff
    s=''.join(c for c in unicodedata.normalize('NFD',s.replace('æ','a').replace('[?]','')) if not unicodedata.combining(c)); s=re.sub(r'j\b','i',s)
    return re.sub(r'\bR[ou]dol(ff?|ph)\b','Rudolf',s).strip()
def split(n): n=glatt(n); return zer(n)
def zer(n): w=n.split(); return (' '.join(w[:-1]),w[-1]) if len(w)>1 else (n,'')
def kurz(raw):
    o=[]
    for l in raw.splitlines():
        c=[x.strip() for x in l.split('|')]
        if len(c)<6: continue
        o.append({'d':c[0],**{f:[(glatt(c[i+1]),'')] if f=='kind' else [split(n.strip()) for n in c[i+1].split(';') if n.strip()] for i,f in enumerate(F)}})
    return o
def lang(raw):
    o=[]
    for l in raw.splitlines():
        try: e=json.loads(l)
        except ValueError: continue
        if e.get('typ')=='taufe': o.append({'d':e.get('iso') or '','g':e.get('geb') or '',**{f:[(glatt(p.get('vorname') or ''),glatt(p.get('nachname') or '')) for p in e.get('personen',[]) if p.get('rolle')==f] for f in F}})
    for e in o: e['kind']=[(a,'') for a,_ in e['kind']]
    return o
A={}
for l in (H/'vergleich/argon_taufen.jsonl').open(): x=json.loads(l); A[x['k'],x['res'] or 'normal']=kurz(x['raw'])
C={}
for f in (*(H/'readings/luthern').glob('*_1*.jsonl'),K/'readings/eintraege_opus.jsonl'):
    for l in f.open(): x=json.loads(l); C[x['k']]=x['raw']
def tag(s):
    try: return datetime.date.fromisoformat(s).toordinal()
    except ValueError: return None
def score(a,b): return sum(1+(ssim(p[1],q[1]) if p[1] else 0) for f in F for p,q in zip(a[f],b[f]) if fsim(p[0],q[0]))+2*any(x[5:]==y[5:] and x for x in(a['d'],a.get('g','')) for y in(b['d'],b.get('g','')))
def pair(X,Y,days=None):
    S=sorted(((score(a,b),-abs(i-j),i,j) for i,a in enumerate(X) for j,b in enumerate(Y) if days is None or min((abs(s-t) for s in map(tag,(a['d'],a.get('g',''))) for t in map(tag,(b['d'],b.get('g',''))) if s and t),default=99)<=days),reverse=True); u,v,o=set(),set(),[]
    for s,_,i,j in S:
        if s>=4 and i not in u and j not in v: u.add(i); v.add(j); o.append((X[i],Y[j]))
    return o
def rep(t,X,Y,days=None):
    P=pair(X,Y,days); c=collections.Counter()
    for a,b in P:
        c['d0']+=1; c['d1']+=any(x and x==y for x in(a['d'],a.get('g','')) for y in(b['d'],b.get('g','')))
        for f in F:
            for p,q in zip(a[f],b[f]):
                if p[0] and q[0]: c['v0']+=1; c['v1']+=fsim(p[0],q[0])
                if p[1] and q[1]: c['n0']+=1; c['n1']+=ssim(p[1],q[1]); c['g1']+=sur(p[1])==sur(q[1])
                if V and ((p[1] and q[1] and not ssim(p[1],q[1])) or not fsim(p[0],q[0])): print('   ',a['d'],f,' '.join(p),'<>',' '.join(q))
    print(f"{t:58s} Einträge {len(X):3d}/{len(Y):3d} gepaart {len(P):3d} | Datum {c['d1']}/{c['d0']} | Vorname {c['v1']}/{c['v0']} {c['v1']/max(1,c['v0']):.0%} | Nachname ähnlich {c['n1']}/{c['n0']} {c['n1']/max(1,c['n0']):.0%}, gleich {c['g1']/max(1,c['n0']):.0%}"); return c
print('1. argon gegen die bestehende Claude-Lesung derselben Seite')
for (k,r),X in sorted(A.items()):
    if k in C: rep(f'{k} {r}',X,lang(C[k]))
print('2. zwei Bücher, dieselben Taufen'); L2=[e for k,r in C.items() if '125.2' in k for e in lang(r)]
for k in('FA29_124.4_p090','FA29_124.4_p105'):
    rep(f'{k} Claude gegen 125.2 Claude',lang(C[k]),L2,3)
    for r in('normal','ultra_high'):
        if (k,r) in A: rep(f'{k} argon {r} gegen 125.2 Claude',A[k,r],L2,3)
rep('FA29_124.4_p105 argon gegen FA29_125.2_p099 argon (ultra)',A['FA29_124.4_p105','ultra_high'],A['FA29_125.2_p099','ultra_high'],3)
for r1,r2 in(('normal','normal'),('ultra_high','ultra_high')):
    rep(f'Zell 274.2 p064 gegen 274.4 p009 argon {r1}',A['FA29_274.2_p064',r1],A['FA29_274.4_p009',r2],3)
rep('Zell 274.2 p064 gegen 274.4 p010 argon normal',A['FA29_274.2_p064','normal'],A['FA29_274.4_p010','normal'],3)
rep('Zell 274.2 p070 gegen 274.4 p025+026 argon normal',A['FA29_274.2_p070','normal'],A['FA29_274.4_p025','normal']+A['FA29_274.4_p026','normal'],3)
