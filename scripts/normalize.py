"""readings/<parish>/ -> readings/.eintraege.json and .halves.json in the form build_data.py expects.
One entry per case: repeated exposures are dropped, years missing on a page are derived from the neighbouring headings and marked."""
import json,collections,re,unicodedata
from common import ROOT,rows,date
CFG=json.load((ROOT/'config/pfarreien.json').open()); P='luthern'; R=ROOT/'readings'/P
BOOKS=CFG[P]['baende']; VOL={b['key']:i+1 for i,b in enumerate(BOOKS)}
KEY=lambda k:f"L_Luthern__{VOL[k[:-5]]:02d}_p0{k[-3:]}_b"
raw={}
OPEN={b['key'] for b in BOOKS if b.get('lesung')=='offen'}      # volumes still being read stay out
for f in [*sorted(R.glob('*.jsonl')),*sorted((R/'argon').glob('jahrzeit*.jsonl'))]:
    for l in f.open():
        d=json.loads(l)
        if d['k'][:-5] not in OPEN: raw[d['k']]=rows(d['raw'])
LAST=1926                                                  # 100 years of protection
years_in=lambda s:[int(v) for v in re.findall(r'(?<!\d)(1[4-9]\d\d)(?!\d)',str(s or ''))]
FIX=json.load((R/'korrekturen.json').open())
def good(k):
    L=[e for e in raw[k] if e.get('typ') in('taufe','ehe','tod','firmung')]
    return sum(bool(date(e.get('iso') or '') or (e.get('iso') or '')[5:7]>'00') for e in L)*10-sum(json.dumps(e,ensure_ascii=False).count('[?]') for e in L)+len(L)
def sig(k): return {((e.get('iso')or'')[5:],*(next(((p.get('vorname') or '')[:3],(p.get('nachname') or '')[:3]) for p in [*(e.get('personen') or []),{}]))) for e in raw[k] if e.get('typ') in('taufe','ehe','tod','firmung')}
drop={}
G=[[f"{v}_p{n:03d}" for n in g] for v,L in FIX['doppelt_fotografiert'].items() for g in L]
K=sorted(raw)
for a,b in zip(K,K[1:]):                                 # exposures that show the same pages
    A,B=sig(a),sig(b)
    if a[:-5]==b[:-5] and len(A)>3 and len(A&B)>=.6*min(len(A),len(B)) and len(B)>3: G.append([a,b])
U={}
for g in G:
    g=[k for k in g if k in raw]; s=set(g).union(*(U.get(k,{k}) for k in g)) if g else set()
    for k in s: U[k]=s
for s in {tuple(sorted(s)) for s in U.values()}:
    best=max(s,key=lambda k:(good(k),k))
    for k in s:
        if k!=best: drop[k]=best
for j in FIX['jahr']:
    for e in raw[j['bild']]:
        for q in('iso','begr'):
            if (e.get(q) or '').startswith(j['gelesen']): e[q]=j['richtig']+e[q][4:]
# ---------- years of the early books ----------
stat=collections.Counter()
def dbl(s):
    """the stroke over n and m doubles the letter"""
    return unicodedata.normalize('NFC',re.sub('([nm])[\u0303\u0304\u0305]',r'\1\1',unicodedata.normalize('NFD',s or '')).replace('nnn','nn').replace('mmm','mm')) if re.search('[ñ\u0303\u0304\u0305]',s or '') else s
def years(L,end):
    """L: entries of one book in order. Explicit years that rise steadily are anchors; between them the turn of the year is where the months start again."""
    Y=[int(e['iso'][:4]) if re.match(r'1[5-9]\d\d',e.get('iso') or '') else 0 for e in L]; M=[int((e.get('iso')or'0000-00')[5:7] or 0) for e in L]
    A=[i for i,y in enumerate(Y) if y and y<=end]; B=[]; prv=[]                       # longest non-decreasing run of explicit years
    for a,i in enumerate(A):
        best,p=1,-1
        for b in range(max(0,a-60),a):
            if Y[A[b]]<=Y[i]<=Y[A[b]]+15 and B[b]+1>best: best,p=B[b]+1,b
        B.append(best); prv.append(p)
    S=[]
    if A:
        a=max(range(len(A)),key=lambda a:B[a])
        while a>=0: S.append(A[a]); a=prv[a]
    S=sorted(S); turn=[0]*len(L); last=0
    for i,m in enumerate(M):
        if m:
            turn[i]=int(bool(last) and last-m>=6); last=m
    acc=[0]
    for i in range(1,len(L)): acc.append(acc[-1]+turn[i])
    import bisect
    for i,e in enumerate(L):
        if Y[i]: e['_q']='' if i in S or not S else 'nachtrag'; stat['Jahr steht da']+=1; continue
        j=bisect.bisect_left(S,i); lo=S[j-1] if j else None; hi=S[j] if j<len(S) else None
        f=Y[lo]+acc[i]-acc[lo] if lo is not None else None; b=Y[hi]-(acc[hi]-acc[i]) if hi is not None else None
        y=f if f is not None else b
        if y is None: e['_q']='ohne'; stat['ohne Jahr']+=1; continue
        ok=f is None or b is None or f==b
        if lo is not None and hi is not None and Y[lo]==Y[hi]: y=b=f=Y[lo]; ok=True          # same year before and after: children are listed apart, so months start again within a year
        elif lo is not None and hi is not None: y=min(max(y,Y[lo]),Y[hi])
        if not ok and b is not None and abs(hi-i)<abs(i-lo): y=max(b,Y[lo])
        e['iso']=f"{y:04d}{(e.get('iso') or '0000-00-00')[4:]}"; e['_q']='abgeleitet' if ok else 'pruefen'; stat['Jahr abgeleitet' if ok else 'Jahr unsicher']+=1
for v,b in {b['key']:b for b in BOOKS}.items():
    if b['art']!='gemischt': continue
    S=collections.defaultdict(list); end=int(re.findall(r'\d{4}',b['jahre'])[-1])
    for k in K:
        if k[:-5]==v and k not in drop:
            ky=sorted(set(map(int,re.findall(r'\b1[5-9]\d\d\b',' '.join(map(str,next((e.get('kopf') or [] for e in raw[k] if e.get('typ')=='seite'),[])))))))
            L=[e for e in raw[k] if e.get('typ') in('taufe','ehe','tod','firmung')]
            if len(ky)==1 and L and not any(re.match(r'1[5-9]',e.get('iso') or '') for e in L) and not(int((L[0].get('iso')or'0000-12')[5:7])>6 and int((L[-1].get('iso')or'0000-01')[5:7])<6):
                i=next((i for i,e in enumerate(L) if (e.get('iso')or'')[5:7]>'00'),0); L[i]['iso']=f"{ky[0]}{(L[i].get('iso')or'0000-00-00')[4:]}"
            for e in L: e['_k']=k; S[e['typ']].append(e)
    for t,L in S.items():
        cnt=collections.Counter((e['_k'],(e.get('iso') or '')[:4]) for e in L)
        solid=lambda e:int(e['iso'][:4]) if re.match(r'1[5-9]\d\d',e.get('iso') or '') and cnt[e['_k'],e['iso'][:4]]>=3 else 0
        if t=='firmung':                                   # a confirmation is one day: the list of names below a heading belongs to its year
            y=0
            for e in L:
                own=re.match(r'1[5-9]\d\d',e.get('iso') or ''); s=solid(e); y=s or y
                if own: e['_q']='' if s or not y or abs(int(own[0])-y)<=2 else 'pruefen'; stat['Jahr steht da']+=1
                elif y: e['iso']=f"{y}{(e.get('iso') or '0000-00-00')[4:]}"; e['_q']='abgeleitet'; stat['Jahr abgeleitet']+=1
                else: e['_q']='ohne'; stat['ohne Jahr']+=1
            continue
        part=[[]]; prev=0                                  # the film is not in order: a jump back of more than 20 years starts a new part
        for k in dict.fromkeys(e['_k'] for e in L):
            Lk=[e for e in L if e['_k']==k]; ys=sorted(filter(None,map(solid,Lk))); m=ys[len(ys)//2] if ys else 0
            if m and prev and prev-m>20: part.append([])
            prev=m or prev; part[-1]+=Lk
        for q in part: years(q,end)
# ---------- output ----------
out={}; halves={}; n=collections.Counter()
SP={'kehrigäng':''}
clean_tag=lambda s:re.sub(r'\s+',' ',str(s or '')).strip(' .,')
for k in K:
    if k in drop: n['Mehrfachaufnahmen']+=1; continue
    v=k[:-5]; b=BOOKS[VOL[v]-1]; s=next((e for e in raw[k] if e.get('typ')=='seite'),{}); o=[]; L=raw[k]
    live={(e['typ'],e.get('iso'),next((p.get('nachname') for p in e.get('personen') or []),'')) for e in L if e.get('typ') in('taufe','ehe','tod') and not e.get('gestrichen')}
    for e in L:
        t=e.get('typ')
        if t not in('taufe','ehe','tod','firmung','jahrzeit','mitglied'): continue
        ps=[{q:dbl(w) if q in('vorname','nachname','von','wohnort') else w for q,w in p.items()} for p in e.get('personen') or [] if p.get('vorname') or p.get('nachname')]
        if not ps: n['ohne Personen']+=1; continue
        if e.get('gestrichen') and (t,e.get('iso'),next((p.get('nachname') for p in ps),'')) in live: n['gestrichen und neu eingetragen']+=1; continue
        x={q:e.get(q) for q in('typ','nr','iso','text','box','unsicher','begr','gestrichen','ort') if e.get(q)}; x['datum']=e.get('datum') or ''; x['personen']=ps; x['bemerkung']=e.get('bem') or ''; x['_q']=e.get('_q','')
        if t=='taufe':
            z=next((p for p in ps if p.get('rolle')=='kind'),None); g=e.get('geb')
            if z and g: z['geb']=g
            if g and not date(e.get('iso') or '') and b['art']=='taufen': x['iso']=g; x['art']='geburt'
            w=e.get('eltern_ehe') or {}
            if w.get('iso'): x['cop']=w['iso']; x['coport']=w.get('ort') or ''
            if e.get('ehelich') is False: x['bemerkung']='; '.join(q for q in('unehelich',x['bemerkung']) if q)
        if t=='ehe': x['trauort']=e.get('ort') or 'Luthern'; x.pop('ort',None)
        if t=='jahrzeit':
            x['bemerkung']='; '.join(q for q in(e.get('messen'),e.get('betrag') and 'Betrag '+str(e['betrag'])) if q)
            for p in ps: p['rolle']='stifter'
            for p in ps:
                if p.get('ort') and not p.get('wohnort'): p['wohnort']=p['ort']
            if e.get('spaeter'): x['bemerkung']='; '.join(q for q in(x['bemerkung'],'von jüngerer Hand') if q)
            own=years_in(e.get('nr'))+years_in(e.get('tag')); txt=years_in(e.get('text')); y=(own or txt or [0])[0]
            if max([0,*own,*txt,*years_in(e.get('betrag'))])>LAST: n['Jahrzeit nach 1926, weggelassen']+=1; continue
            if v=='FA29_126.8' and not y and e.get('spaeter'): n['undatierter Nachtrag, weggelassen']+=1; continue
            x['datum']=clean_tag(e.get('tag')); x['iso']=f'{y}-00-00' if y else ''; x['_q']='genannt' if y else ''
            if years_in(x.get('nr')): x.pop('nr')                 # the number in the margin is the year
        if re.match(r'\d{4}-02-29',x.get('iso') or '') and not date(x['iso']): x['iso']=x['iso'][:8]+'00'; x['_q']='pruefen'; stat['29. Februar in keinem Schaltjahr']+=1
        o.append(x); n[t]+=1
    key=KEY(k); out[key]=[{'typ':'seite','seitenzahl':s.get('fol') or ', '.join(filter(None,s.get('seitenzahl') or []))},*o]
H={}
for v in VOL:
    f=R/f'{v}.json'
    if f.exists():
        for k,b in json.load(f.open()).items():
            if b['buch']: c=b['buch']; H[KEY(k)[:-2]]={'w':c[2]-c[0],'h':c[3]-c[1],'b':[0,0,c[2]-c[0],c[3]-c[1]],'bild':k}
json.dump(out,(R.parent/'.eintraege.json').open('w'),ensure_ascii=False); json.dump(H,(R.parent/'.halves.json').open('w'))
json.dump({'jahre':stat,'n':n},(R.parent/'.norm.json').open('w'),ensure_ascii=False)
print(dict(n)); print(dict(stat))
