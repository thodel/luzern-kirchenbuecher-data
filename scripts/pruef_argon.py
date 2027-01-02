"""Checks of the argon readings (anniversary books, register FA 29/125.1). usage: pruef_argon.py <lesung.jsonl>"""
import collections,json,re,sys
from pathlib import Path
from names import fsim,ssim,sur
H=Path(__file__).parent.parent; L=[x for x in map(json.loads,open(sys.argv[1])) if x['raw']]
# anniversary books
c=collections.defaultdict(collections.Counter); J=collections.defaultdict(list); bad=[]; rep=[]
for x in L:
    v=x['k'][5:10]
    if v=='125.1': continue
    O=[]; c[v]['seiten']+=1; end=None; lines=[]
    for l in x['raw'].splitlines():
        l=l.strip()
        if not l or l.startswith('```'): continue
        try: o=json.loads(l)
        except ValueError: c[v]['kaputte Zeile']+=1; bad.append((x['k'],l[:80])); continue
        O.append(o); end=o.get('n') if o.get('typ')=='ende' else end
    n=sum(o.get('typ')=='jahrzeit' for o in O); c[v]['jahrzeit']+=n; c[v]['personen']+=sum(len(o.get('personen',[])) for o in O); c[v]['leer']+=any(o.get('leer') for o in O); c[v]['unsicher']+=sum(bool(o.get('unsicher')) for o in O)
    if end is None and not any(o.get('leer') for o in O): c[v]['ohne Schluss']+=1
    elif end is not None and end!=n: c[v]['Zahl stimmt nicht']+=1
    t=collections.Counter(o.get('text','') for o in O if len(o.get('text',''))>25)
    if t and t.most_common(1)[0][1]>3: rep.append((x['k'],t.most_common(1)[0]))
    for o in O:
        for p in o.get('personen',[]): J[v].append((p.get('vorname') or '',p.get('nachname') or ''))
for v,k in sorted(c.items()): print(v,dict(k))
print('kaputt',bad[:6]); print('Wiederholungen',rep[:6])
known={sur(p[2]) for p in json.load((H/'site/data/persons.json').open()) if p[2]}
for v,P in sorted(J.items()): N=[sur(b) for a,b in P if b]; print(v,'Nachnamen, die in den Kirchenbüchern vorkommen:',sum(n in known for n in N),'/',len(N))
# register: year + number against FA 29/125.2
B=collections.defaultdict(list)
for l in (H/'readings/luthern/ehen_taufen_1834-1875.jsonl').open():
    x=json.loads(l)
    if '125.2' not in x['k']: continue
    for q in x['raw'].splitlines():
        try: e=json.loads(q)
        except ValueError: continue
        if e.get('typ')!='taufe': continue
        k=next((p for p in e.get('personen',[]) if p.get('rolle')=='kind'),{}); y=(e.get('geb') or e.get('iso') or '')[:4]
        if y.isdigit(): B[int(y),re.sub(r'\D','',str(e.get('nr') or ''))].append((k.get('vorname') or '',k.get('nachname') or '',x['k']))
r=collections.Counter(); used=set(); off=[]; E=0
for x in sorted((x for x in L if '125.1' in x['k']),key=lambda x:x['k']):
    y=None; col=None; m=re.search(r'ENDE\s*\|\s*(\d+)',x['raw']); rows=[]
    for l in x['raw'].splitlines():
        a=[s.strip() for s in l.split('|')]
        if re.match(r'[lr]\d',a[0]) and len(a)>=6: rows.append(a)
    r['seiten']+=1; r['leer']+=not rows; r['zahl falsch']+=bool(m and int(m[1])!=len(rows)); r['ohne ende']+=bool(rows and not m)
    for a in rows:
        g=re.search(r'1[78]\d\d',a[4]); y=int(g[0]) if g else y; n=re.sub(r'\D','',a[5]); r['eintraege']+=1
        if not y or not n: r['ohne Jahr oder Nummer']+=1; continue
        def hit(Y): return next((b for b in B.get((Y,n),()) if ssim(a[2],b[1]) and (not b[0] or fsim(a[1],b[0]) or a[1].lower().startswith('kind'))),None)
        b=hit(y)
        if b: r['gleich']+=1; used.add((y,n,b[2])); continue
        o=next((d for d in(-1,1,-2,2) if hit(y+d)),None)
        if o: r[f'Jahr {o:+d}']+=1; used.add((y+o,n,hit(y+o)[2])); continue
        w=B.get((y,n))
        if w: r['Nummer da, anderer Name']+=1; off.append((x['k'][-4:],y,n,a[1],a[2],w[0][:2]))
        else: r['Nummer fehlt im Taufbuch']+=1
print('Register',dict(r)); print('Taufen im Buch',sum(map(len,B.values())),'davon im Register gefunden',len(used)); print(*off[:45],sep='\n')
