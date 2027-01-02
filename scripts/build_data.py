"""readings/ -> site/data/: entries, persons (merged only on named evidence), families, places, checks."""
import json,re,collections,calendar,datetime as D
from common import ROOT,load,date
from names import fore,sur,fsim,ssim,base,lev
CFG=json.load((ROOT/'config/pfarreien.json').open()); BOOKS=CFG['luthern']['baende']; VOL={i+1:(b['titel'],b['jahre'],b['signatur'],b['record']) for i,b in enumerate(BOOKS)}
TYP={'taufe':'t','ehe':'e','tod':'d','firmung':'f','jahrzeit':'j'}
H=json.load((ROOT/'readings/.halves.json').open())
VK=lambda k:k[11:13]                                      # K_Kallnach_01_p0005_r -> volume, image
PK=lambda k:k[15:19]
W=lambda p,*k:next((p[x] for x in k if p.get(x)),'')
def clean(s): return re.sub(r'\s+',' ',s or '').strip(' ,;')
# ---------- entries ----------
raw=json.load((ROOT/'readings/.eintraege.json').open()); E=[]; pageyear={}
for k in sorted(raw):
    seite=next((x for x in raw[k] if x.get('typ')=='seite'),{}); pageyear[k]=seite.get('jahr')
    n=0
    for i,e in enumerate(raw[k]):
        if e.get('typ') not in TYP: continue
        iso=e.get('iso') or '0000-00-00'; y=int(iso[:4]) if iso[:4].isdigit() else 0
        yq=e.get('_q') or ''
        if not y and seite.get('jahr'): y=int(seite['jahr']); yq='seite'
        late=date(e.get('gemeldet') or '')
        if y and seite.get('jahr') and abs(y-int(seite['jahr']))>2 and not late: yq='pruefen'
        z=next((p for p in e.get('personen') or [] if p.get('rolle')=='kind'),{}); tf,gb,co=[date(v or '') for v in(iso,z.get('geb'),e.get('cop'))]
        if gb and tf and not 0<=(tf-gb).days<=400 or co and tf and co>tf: yq=yq or 'datum'
        ehe=e['typ']=='ehe'; vk=e.get('verk') if date(e.get('verk') or '') else ''
        if ehe:
            a,b=date(vk),date(iso); g=[date(p.get(q) or '') for p in e.get('personen') or [] if p.get('rolle') in('braeutigam','braut') for q in('get','geb')]
            if b and yq=='pruefen' and y<int(seite.get('jahr') or 0): yq='nachtrag'                # contracted abroad years before, entered later
            elif yq not in('pruefen','nachtrag') and (a and b and not 0<=(b-a).days<=400 or b and any(x and not 15<=(b-x).days/365.25<=90 for x in g)): yq='datum'
        ps=[p for p in e.get('personen') or [] if p.get('vorname') or p.get('nachname')]
        E.append({'id':f"{VK(k)}-{PK(k)}-{i}",'k':k,'t':TYP[e['typ']],'vol':int(VK(k)),'nr':str(e.get('nr') or ''),'d':clean(e.get('datum')),'iso':iso if y and iso[:4]!='0000' else (f'{y}{iso[4:]}' if y else ''),'y':y,'yq':yq,'x':e.get('text',''),'a':e.get('alter'),'box':e.get('box'),'u':e.get('unsicher') or [],'ps':ps,'s':clean(str(seite.get('seitenzahl') or '')),'ort':clean(e.get('trauort') if ehe else e.get('ort')),'verk':vk,'nv':False,'co':clean(e.get('coport')),'cop':e['cop'] if date(e.get('cop') or '') else '','wie':str(e.get('wie') or ''),'geb':e.get('art')=='geburt','begr':e['begr'] if date(e.get('begr') or '') else '','urs':clean(e.get('ursache')),'bem':clean(e.get('bemerkung')),'str':bool(e.get('gestrichen'))})
        n+=1
# ---------- mentions ----------
M=[]
def mention(e,p,i):
    r=p.get('rolle','andere'); m={'e':e['id'],'r':r,'v':clean(p.get('vorname')),'n':clean(W(p,'ledigname','nachname')),'m':clean(p.get('nachname')) if p.get('ledigname') and p.get('ledigname')!=p.get('nachname') else '','o':clean(p.get('von')),'w':clean(p.get('wohnort')),'st':clean(p.get('stand')),'vw':clean(p.get('verwandt')),'g':p.get('geb') if date(p.get('geb') or '') else '','y':e['y'],'t':e['t'],'i':i}
    if re.fullmatch(r'(all)?hier(iger)?|von hier|hujas|hic',m['o'],re.I): m['o']='Luthern'      # the text keeps «v. hier»
    if r in('braeutigam','braut'):
        m['gt']=p.get('get') if date(p.get('get') or '') else ''; m['g']=m['g'] or m['gt']; m['gp']=clean(p.get('geburtsort') or p.get('taufort'))
    if r=='kind' and date(p.get('gest') or ''): m['gst']=p['gest']
    
    if date(m['g']) and date(e['iso']) and date(m['g'])>date(e['iso'])+D.timedelta(3): e['u']=e['u']+['Geburtsdatum '+m['g']+' liegt nach dem Eintrag']; m['g']=''
    m['id']=f"{e['id']}-{i}"; M.append(m); return m
BY={}
for e in E:
    e['ms']=[mention(e,p,i) for i,p in enumerate(e['ps'])]; BY[e['id']]=e
def role(e,r): return next((m for m in e['ms'] if m['r']==r),None)
def yearsback(d0,a):
    if not d0 or not a: return None
    try: j,m,t=[int(x or 0) for x in a]
    except (ValueError,TypeError): return None
    if not(j or m or t): return None
    y=d0.year-j; mo=d0.month-m
    while mo<1: mo+=12;y-=1
    if y<1500: return None
    return D.date(y,mo,min(d0.day,calendar.monthrange(y,mo)[1]))-D.timedelta(t)
for e in E:
    if e['t']=='d':
        q=yearsback(date(e['iso']),e['a']); m=role(e,'verstorben')
        if q and m: m['gb']=q.isoformat()
# ---------- merging (union-find, every union keeps its reason) ----------
U={m['id']:m['id'] for m in M}; WHY=[]
def find(a):
    while U[a]!=a: U[a]=U[U[a]]; a=U[a]
    return a
PA={'vater':[('kind','vater'),('verstorben','vater'),('vater','grossvater_v'),('mutter','grossvater_m'),('braeutigam','vater_braeutigam'),('braut','vater_braut')],
    'mutter':[('kind','mutter'),('verstorben','mutter'),('braeutigam','mutter_braeutigam'),('braut','mutter_braut')]}
KNOWN=collections.defaultdict(dict)                        # root -> its father and mother, as far as an entry names them
for e in E:
    for q,L in PA.items():
        for c,p in L:
            z=role(e,p)
            if z:                                         # also without a forename («des alt Statthalters Sohn»)
                for m in e['ms']:
                    if m['r']==c: KNOWN[m['id']][q]=z
def clash(x,y):
    """two roots contradict: a named father or mother differs, here or further up"""
    if x==y: return False
    kx,ky=KNOWN.get(x,{}),KNOWN.get(y,{})
    return any((agree if q=='vater' else magree)(kx[q],ky[q]) is False or clash(find(kx[q]['id']),find(ky[q]['id'])) for q in kx if q in ky)
LIFE={}                                                     # root -> what one life has to hold together: births as mother/father, own birth, weddings
def life(m):
    e,r=m['_e'],m['r']; y=e['y']; z={'m':[],'f':[],'b':[],'w':[],'d':[date(e['iso']).toordinal()] if r=='verstorben' and date(e['iso']) else []}
    if y and e['t']=='t' and r in('mutter','vater') and not e.get('nv'): z['m' if r=='mutter' else 'f']=[y,y]
    if y and r=='kind' and e['t']=='t': z['b']=[y,y]
    g=date(m['g'] or m.get('gb') or '')
    if g and r in('braeutigam','braut','verstorben'): z['b']=[g.year,g.year]
    if y and e['t']=='e' and r in('braeutigam','braut'):
        o=role(e,'braut' if r=='braeutigam' else 'braeutigam')
        if o: z['w']=[(y,sur(o['n']),fore(o['v']).split(' ')[0])]
    return z
def possible(x,y):
    """two roots as one life: no mother bears over more than 30 years or outside 14-52, no father over more than 50, no couple marries twice"""
    a,b=LIFE[x],LIFE[y]; z={k:([min(a[k]+b[k]),max(a[k]+b[k])] if a[k]+b[k] else []) for k in 'mfb'}; z['w']=a['w']+b['w']; z['d']=a['d']+b['d']
    if z['d'] and max(z['d'])-min(z['d'])>3: return None
    if z['d'] and z['b'] and D.date.fromordinal(min(z['d'])).year<z['b'][0]: return None
    if z['m'] and z['m'][1]-z['m'][0]>30 or z['f'] and z['f'][1]-z['f'][0]>50 or z['b'] and z['b'][1]-z['b'][0]>3: return None
    for k,lo,hi in(('m',14,52),('f',15,80)):
        if z['b'] and z[k] and (z[k][0]-z['b'][1]<lo or z[k][1]-z['b'][0]>hi): return None
    if any(p[1:]==q[1:] and abs(p[0]-q[0])>1 for p in a['w'] for q in b['w']): return None
    return z
def union(a,b,why):
    """joins two mentions unless what is known of their parents contradicts; parents that agree are joined along"""
    if not a or not b: return False
    x,y=find(a['id']),find(b['id'])
    if x==y: return True
    kx,ky=KNOWN[x],KNOWN[y]; both=[q for q in('vater','mutter') if q in kx and q in ky]
    z=possible(x,y)
    if clash(x,y) or z is None: return False
    LIFE[x]=z; U[y]=x; WHY.append((a['id'],b['id'],why)); pairs=[(kx[q],ky[q]) for q in both]; KNOWN[x]={**ky,**kx}
    for p,q in pairs: union(p,q,'Eltern derselben Person')
    return True
def nm(a,b): return bool(a and b) and fsim(a['v'],b['v']) and ssim(a['n'],b['n'])
def agree(a,b):
    """None unknown, True same, False different forename (of a father, usually)."""
    return None if not a or not b or not a['v'] or not b['v'] else fsim(a['v'],b['v'])
def magree(a,b):
    """mothers: the family name has to fit as well"""
    r=agree(a,b)
    return False if r and a['n'] and b['n'] and not ssim(a['n'],b['n']) else r
PL=lambda s:{base(x) for x in re.split(r'[,;/]| zu | im | in | bei | auf ',' '+(s or '')+' ') if len(base(x))>3 and base(x) not in('luthern','lutheren','luther','kirchgemeinde','allhier','dorf','luzern','willisau')}      # the village itself proves nothing
def place(a,b): return bool(PL(a['w'])&PL(b['w']))
def parish(e): return re.sub(r'(.)\1',r'\1',base(re.split(r'[,(]| K[at]n?t?\.? | C[at]?n?t?\.? | im | i\. | in | zu | St\.? |-',re.sub(r'^(zu|in|im) ','',e.get('ort') or ''))[0]).replace('th','t').replace('y','i').replace('ck','k')).replace(' ','')
def bday(e):
    k=role(e,'kind') or role(e,'verstorben'); return k and date(k['g'] or k.get('gb') or '') or (date(e['iso']) if e['t']=='t' else None)
checks=collections.defaultdict(list)
T=[e for e in E if e['t']=='t']; Dd=[e for e in E if e['t']=='d']; Eh=[e for e in E if e['t']=='e']
for e in E:
    for m in e['ms']: m['_e']=e; LIFE[m['id']]=life(m)
births=collections.defaultdict(list)
for e in T:
    k=role(e,'kind')
    if not k: continue
    e['b']={x for x in(date(k['g']),date(e['iso'])) if x}
    for x in e['b']: births[x].append(e)
def fam(e): return role(e,'vater'),role(e,'mutter')
def join(t,v,why,f,mu,w='Eltern desselben Kindes'):
    if not union(role(t,'kind'),v,why): return False
    tf,tm=fam(t)
    if agree(f,tf): union(tf,f,w)
    if agree(mu,tm) and magree(mu,tm) is not False: union(tm,mu,w)
    return True
# the same child in two books: register of baptisms and, from 1867 on, register of births; also baptisms elsewhere entered twice
for d,L in sorted(births.items()):
    for i,t in enumerate(L):
        for u in L[i+1:]:
            a,b=role(t,'kind'),role(u,'kind')
            if t is u or not(date(a['g'])==date(b['g'])==d or date(t['iso'])==date(u['iso'])==d) or not nm(a,b): continue
            (f,mu),(f2,mu2)=fam(t),fam(u); ok=[agree(f,f2),magree(mu,mu2)]
            if False in ok or True not in ok: continue
            join(t,b,'Zweimal eingetragen: Name, Geburts- oder Tauftag und Eltern gleich',f2,mu2)
            if t['vol']!=u['vol'] and not t.get('zwei') and not u.get('zwei'): checks['zwei'].append([t['id'],u['id']]); t['zwei']=u['id']; u['zwei']=t['id']
# the same death or wedding in two books (FA 29/124.4 and the printed forms from 1834 on)
def twice(L,who,why):
    I=collections.defaultdict(list)
    for e in L:
        if date(e['iso']): I[date(e['iso'])].append(e)
    for e in L:
        d=date(e['iso'])
        if not d or e['vol']!=4 or e.get('zwei'): continue
        C=[u for n in range(-3,4) for u in I.get(d+D.timedelta(n),()) if u['vol']!=4 and not u.get('zwei') and all(nm(role(e,w),role(u,w)) for w in who) and False not in(agree(role(e,'vater'),role(u,'vater')),magree(role(e,'mutter'),role(u,'mutter')))]
        if len(C)==1 and all([union(role(e,w),role(C[0],w),why) for w in who]):
            e['zwei']=C[0]['id']; C[0]['zwei']=e['id']; checks['zwei'].append([e['id'],C[0]['id']])
            for w in('vater','mutter','ehepartner'):
                if nm(role(e,w),role(C[0],w)): union(role(e,w),role(C[0],w),'Derselbe Eintrag in zwei Büchern')
twice(Dd,['verstorben'],'Zweimal eingetragen: Name und Todestag (höchstens drei Tage Abweichung) gleich')
twice(Eh,['braeutigam','braut'],'Zweimal eingetragen: beide Namen und Trautag (höchstens drei Tage Abweichung) gleich')
# death -> baptism
for e in Dd:
    v=role(e,'verstorben')
    if not v: continue
    f,mu=fam(e); g=date(v['g']); q=date(v.get('gb') or ''); best=None
    if g:
        L=[t for t in births.get(g,()) if nm(role(t,'kind'),v) and False not in(agree(f,fam(t)[0]),magree(mu,fam(t)[1]))]
        if L and len({find(role(t,'kind')['id']) for t in L})==1: best=(0,L[0]); why='Geburts- oder Taufdatum im Sterbebuch stimmt mit dem Taufrodel überein, Name gleich'
    if not best and q:
        prec=1 if (e['a'][2] or 0) else (16 if (e['a'][1] or 0) else 200); C=[]
        for delta in range(0,4 if prec==1 else 46 if prec<200 else 201):
            for x in {q+D.timedelta(delta),q-D.timedelta(delta)}:
                for t in births.get(x,()):
                    if not nm(role(t,'kind'),v): continue
                    ok=[agree(f,fam(t)[0]),magree(mu,fam(t)[1])]
                    if False in ok: continue
                    if ok.count(True)==2 or ok.count(True)==1 and delta<=(3 if prec==1 else 31) or not ok.count(True) and prec==1 and delta<=1: C.append((delta,t,ok.count(True)))
        K={t['id'] for _,t,_ in C}
        if C and (len(K)==1 or C[0][0]<min([d for d,t,_ in C if t['id']!=C[0][1]['id']] or [999])):
            best=C[0][:2]; n=C[0][2]; why=(f"Alter beim Tod ergibt den {q.day}.{q.month}.{q.year}; Taufe/Geburt laut Taufrodel {best[0]} Tage daneben" if best[0] else 'Alter beim Tod ergibt genau den Geburts- oder Tauftag laut Taufrodel')+(', Name und '+('Eltern' if n==2 else 'ein Elternteil')+' gleich' if n else ', Name gleich')
    if q and e['a'] and e['a'][2]: checks['tod'].append([e['id'],best[1]['id'] if best else '',best[0] if best else None])
    if best and join(best[1],v,why,f,mu): e['taufe']=best[1]['id']
# marriage -> baptism
for e in Eh:
    for r in('braeutigam','braut'):
        p=role(e,r); g=p and date(p['g']); pf,pm=role(e,'vater_'+r),role(e,'mutter_'+r)
        if not g: continue
        hit=list({find(role(t,'kind')['id']):t for x in(g,date(p.get('gt') or '')) if x for t in births.get(x,()) if nm(role(t,'kind'),p) and False not in(agree(pf,fam(t)[0]),magree(pm,fam(t)[1]))}.values())
        here=bool(re.search(r'\b(hier|allhier|luthern)\b',base(p.get('gp','')))) and g.year>=1834
        if here: checks['ehe'].append([e['id'],r,hit[0]['id'] if hit else ''])
        if len(hit)==1:
            join(hit[0],p,'Geburts- oder Taufdatum im Ehebuch stimmt mit dem Taufrodel überein, Name gleich',pf,pm)
# ---------- couples: parents, spouses, widows ----------
# one row per couple named in an entry: what is known of the two, and what the wedding day is
CP=[]
for e in E:
    R={m['r']:m for m in e['ms']}
    def cp(a,b,kind,fa=None,fb=None,wed=''):
        x,y=R.get(a),R.get(b)
        if x and y and x['v'] and y['v'] and x['n'] and y['n'] and e['y'] and '?' not in x['v']+x['n']+y['v']+y['n']: CP.append({'e':e,'x':x,'y':y,'k':kind,'fx':R.get(fa),'fy':R.get(fb),'w':date(wed),'o':e['y']})
    if e['t']=='t' or e['t']=='d': cp('vater','mutter','eltern','grossvater_v','grossvater_m',e['cop'])
    if e['t']=='d':
        v=R.get('verstorben'); s=R.get('ehepartner')
        if v and s:
            w=any(x in base(v['st']+' '+v['vw']+' '+e['x'][:80]) for x in('frau','weib','wittwe','wittib','witwe','gattin')) or v['m']
            cp(*(('ehepartner','verstorben','tot',None,'vater') if w else ('verstorben','ehepartner','tot','vater',None)))
    if e['t']=='e':
        cp('braeutigam','braut','ehe','vater_braeutigam','vater_braut',e['iso'])
        for z in('braeutigam','braut'): cp('vater_'+z,'mutter_'+z,'schwieger')
N4=lambda c:(sur(c['x']['n']),fore(c['x']['v']).split(' ')[0],sur(c['y']['n']),fore(c['y']['v']).split(' ')[0])
CG=collections.defaultdict(list)
for c in CP: CG[N4(c)].append(c)
def kn(m,q): return KNOWN[find(m['id'])].get(q)
def test(a,b):
    """evidence that two couples of the same four names are one: (number of fathers agreeing, same wedding day, farm) or None if contradicted"""
    if not fsim(a['x']['v'],b['x']['v']) or not fsim(a['y']['v'],b['y']['v']): return None
    span=abs(a['o']-b['o'])
    if span>(70 if 'tot' in(a['k'],b['k']) or 'schwieger' in(a['k'],b['k']) else 26): return None
    if a['w'] and b['w'] and abs((a['w']-b['w']).days)>45: return None
    for p,q in((a,b),(b,a)):
        if p['k']=='ehe' and p['w'] and q['k']=='eltern' and q['o']<p['o']-1: return None
        if p['k']=='ehe' and q['k']=='tot' and q['o']<p['o']: return None
        if p['k']=='ehe' and q['k']=='schwieger' and q['o']<p['o']+14: return None
    if a['k']==b['k']=='ehe' and a['e'].get('zwei')!=b['e']['id']: return None
    if a['e']['t']==b['e']['t']=='t':
        p,q=bday(a['e']),bday(b['e'])
        if p and q and 3<abs((p-q).days)<250:
            k,l=role(a['e'],'kind'),role(b['e'],'kind')
            if fore(k['v'])!=fore(l['v']): return None      # no mother has two children so close; the same name is the same child, one date misread
    F=[agree(a['fx'] or kn(a['x'],'vater'),b['fx'] or kn(b['x'],'vater')),agree(a['fy'] or kn(a['y'],'vater'),b['fy'] or kn(b['y'],'vater'))]
    M2=[magree(kn(a[z],'mutter'),kn(b[z],'mutter')) for z in 'xy']
    if False in F or False in M2 or clash(find(a['x']['id']),find(b['x']['id'])) or clash(find(a['y']['id']),find(b['y']['id'])): return None
    return F.count(True)+M2.count(True),bool(a['w'] and b['w']),place(a['x'],b['x']) or place(a['y'],b['y'])
def marry(a,b,why):
    if possible(find(a['x']['id']),find(b['x']['id'])) is None or possible(find(a['y']['id']),find(b['y']['id'])) is None: return False
    if union(a['x'],b['x'],why): return union(a['y'],b['y'],why)
    return False
# how many weddings of these four names can be meant (marriage registers 1727-1875)
def weddings(a,y): return [c for c in CG[N4(a)] if c['k']=='ehe' and y-45<=c['o']<=y+1 and not(c['e'].get('zwei') and c['e']['vol']==4)]
STEP3=1860                                              # first year from which every wedding of the last 25 years is read
MEAS=collections.Counter()
def measure():
    for L in CG.values():
        for i,a in enumerate(L):
            for b in L[i+1:]:
                if a['k'] not in('eltern','ehe') or b['k'] not in('eltern','ehe') or a['k']==b['k']=='ehe' or abs(a['o']-b['o'])>24 or not fsim(a['x']['v'],b['x']['v']) or not fsim(a['y']['v'],b['y']['v']): continue
                p,q=agree(a['fx'],b['fx']),agree(a['fy'],b['fy']); w=None if not(a['w'] and b['w']) else abs((a['w']-b['w']).days)<=45
                bd=[bday(z['e']) for z in(a,b)]; near=a['e']['t']==b['e']['t']=='t' and all(bd) and 3<abs((bd[0]-bd[1]).days)<250
                if near: MEAS['zu nah beieinander',p,q]+=1; continue
                one=len(weddings(a,min(a['o'],b['o'])))==1
                if p is not None and q is not None:
                    MEAS['alle vier Namen: beide Väter gleich',p and q]+=1
                    if p: MEAS['Vater des Mannes gleich: auch Vater der Frau',q]+=1
                    if q: MEAS['Vater der Frau gleich: auch Vater des Mannes',p]+=1
                    if one: MEAS['nur eine Trauung dieser Namen: beide Väter gleich',p and q]+=1
                if w and p is not None: MEAS['gleicher Trautag: Vater des Mannes gleich',p]+=1
                if p and w is not None: MEAS['Vater des Mannes gleich: gleicher Trautag',w]+=1
                if place(a['x'],b['x']) and p is not None and q is not None: MEAS['gleiche Wohnstelle: beide Väter gleich',p and q]+=1
measure()
# strongest evidence first, so that contradictions known by then keep the weaker ones apart
for step in(1,2,3):
    for L in CG.values():
        for i,a in enumerate(L):
            for b in L[i+1:]:
                if find(a['x']['id'])==find(b['x']['id']) and find(a['y']['id'])==find(b['y']['id']): continue
                z=test(a,b)
                if not z: continue
                n,w,p=z
                if step==1 and (n>=2 or w): marry(a,b,'Gleiches Ehepaar: alle vier Namen'+(', gleicher Trautag' if w else '')+(f', {n} Elternteile gleich' if n>1 else ', ein Elternteil gleich' if n else ''))
                if step==2 and n==1: marry(a,b,'Gleiches Ehepaar: alle vier Namen, ein Elternteil gleich'+(', gleiche Wohnstelle' if p else '')+', kein Widerspruch')
                if step==3 and min(a['o'],b['o'])>=STEP3:
                    W1=weddings(a,min(a['o'],b['o'])); W2=weddings(b,max(a['o'],b['o']))
                    if len(W1)==1 and len(W2)==1 and W1[0] is W2[0]: marry(a,b,'Gleiches Ehepaar: alle vier Namen, die Eherodel kennen nur eine Trauung dieser Namen, kein Widerspruch')
# one couple, two children of the same name within eight months: one child, entered twice, one of the dates misread or miswritten
KD=collections.defaultdict(list)
for t in T:
    k,(f,mu)=role(t,'kind'),fam(t)
    if k and f and mu and k['v'] and bday(t): KD[find(f['id']),find(mu['id']),fore(k['v'])].append((bday(t),t,k))
for L in KD.values():
    L.sort(key=lambda x:(x[0],x[1]['id']))
    for (d,t,k),(d2,u,k2) in zip(L,L[1:]):
        if find(k['id'])!=find(k2['id']) and abs((d2-d).days)<250 and union(k,k2,'Zweimal eingetragen: Name und Eltern gleich, die Geburtstage weichen voneinander ab'):
            if t['vol']!=u['vol'] and not t.get('zwei') and not u.get('zwei'): checks['zwei'].append([t['id'],u['id']]); t['zwei']=u['id']; u['zwei']=t['id']
# a wedding day named in a baptism or birth entry against the marriage registers
for c in CP:
    if c['k']=='eltern' and c['w'] and c['w'].year>=1834 and base(c['e']['co']) in('','luthern') and c['e']['t']=='t':
        L=[(abs((c['w']-d['w']).days),d['e']['id']) for d in CG[N4(c)] if d['k']=='ehe' and d['w']]
        checks['trautag'].append([c['e']['id'],*(min(L)[::-1] if L else ('',None))])
extra=[]; ALIAS={}
# ---------- persons ----------
G=collections.defaultdict(list)
for m in M: G[find(m['id'])].append(m)
allE={**BY,**{x['id']:x for x in extra}}
pid={}; P={}
for root,ms in G.items():
    ms.sort(key=lambda m:(m['y'] or 9999,m['id'])); i=ms[0]['id']
    for m in ms: pid[m['id']]=i
    names=collections.Counter((m['v'],m['n']) for m in ms if m['v'] and m['n']) or collections.Counter((m['v'],m['n']) for m in ms)
    v,n=max(names,key=lambda x:(names[x],len(x[0])))
    P[i]={'id':i,'v':v,'n':n,'ms':ms}
json.dump({'pid':pid},(ROOT/'readings/.pid.json').open('w'))
def rel(e):
    R={m['r']:pid[m['id']] for m in e['ms'] if m['r'] not in('pate','patin','andere','kind')}; o=[]
    def add(a,b,x,y):
        if a and b and a!=b: o.append((a,b,x)); o.append((b,a,y))
    kids=[pid[m['id']] for m in e['ms'] if m['r'] in('kind','firmling')]+([R['verstorben']] if 'verstorben' in R else [])
    if e['t'] in 'tdf':
        for k in kids: add(k,R.get('vater'),'vater','kind'); add(k,R.get('mutter'),'mutter','kind')
        add(R.get('vater'),R.get('mutter'),'partner','partner'); add(R.get('vater'),R.get('grossvater_v'),'vater','kind'); add(R.get('mutter'),R.get('grossvater_m'),'vater','kind')
        add(R.get('verstorben'),R.get('ehepartner'),'partner','partner')
    if e['t']=='e':
        add(R.get('braeutigam'),R.get('braut'),'partner','partner')
        for r in('braeutigam','braut'): add(R.get(r),R.get('vater_'+r),'vater','kind'); add(R.get(r),R.get('mutter_'+r),'mutter','kind')
        for r in('braeutigam','braut'): add(R.get('vater_'+r),R.get('mutter_'+r),'partner','partner')
    if e['t']=='r': a,b=[pid[m['id']] for m in e['ms']]; add(a,b,'partner','partner')
    for m in e['ms']:
        if m['r'] in('pate','patin'):
            for k in kids: add(k,pid[m['id']],m['r'],'patenkind')
    return o
REL=collections.defaultdict(dict)
for e in allE.values():
    for a,b,x in rel(e): REL[a].setdefault((x,b),[]).append(e['id'])
def born(p):
    for key,q in(('g','geb'),('gb','alter')):
        for m in p['ms']:
            if m.get(key): return m[key],('get' if m['r'] in('braeutigam','braut') else q)
    for m in p['ms']:
        if m['r']=='kind' and m['t']=='t' and date(BY[m['e']]['iso']) and BY[m['e']]['iso']: return BY[m['e']]['iso'],'get'
    return '',''
FEM=set('anna barbara elisabeth katharina magdalena margaritha verena rosina maria marianna christina susanna luise louise lina ida emma sophie bertha karolina caroline julie marie rosa lucia salome eva sara cleophe esther judith friederike adelheid emilie amalia jenny cecile henriette josephine wilhelmine agatha regina dorothea ursula apollonia henrica bendichta'.split())
index=[];persons={}
for i,p in P.items():
    ms=p['ms']; R=[m['r'] for m in ms]; b,bq=born(p); ys=[m['y'] for m in ms if m['y']]
    sex='w' if any(r in('mutter','patin','braut','mutter_braut','mutter_braeutigam') for r in R) else 'm' if any(r in('vater','pate','braeutigam','pfarrer') or r.startswith(('grossvater','vater_')) for r in R) else ('w' if fore(p['v']).split() and fore(p['v']).split()[0] in FEM else 'm' if p['v'] else '')
    dth=next((BY[m['e']]['iso'] for m in ms if m['r']=='verstorben' and BY[m['e']]['iso']),'') or next((m['gst'] for m in ms if m.get('gst')),'')
    org=collections.Counter(m['o'] for m in ms if m['o']); wo=[]
    for m in ms:
        if m['w'] and m['w'] not in wo: wo.append(m['w'])
    for m in ms:
        q=BY[m['e']]['ort'] if m['e'] in BY and m['r'] in('kind','vater','mutter') else ''
        if q and q not in wo: wo.append(q)
    fa=next((x[1] for x in REL[i] if x[0]=='vater'),''); mar=next((m['m'] for m in ms if m['m']),'')
    ty=''.join(sorted({'r' if m['t']=='r' else {'stifter':'j','firmling':'f','kind':'t','braeutigam':'e','braut':'e','verstorben':'d','pate':'p','patin':'p','pfarrer':'x'}.get(m['r'],'v') for m in ms}))
    index.append([i,p['v'],p['n'],mar,sex,b,bq,dth,min(ys) if ys else 0,max(ys) if ys else 0,org.most_common(1)[0][0] if org else '',wo[:2],ty,P[fa]['v'] if fa in P else '',len({m['e'] for m in ms}),sur(p['n']),fore(p['v'])])
    persons[i]={'ev':[[m['e'],m['r'],' '.join(x for x in(m['v'],m['n']) if x)+(f" (verh. {m['m']})" if m['m'] else ''),m['o'],m['w'],m['st'],m['vw']] for m in ms],'rel':[[x,b,sorted(set(v))] for (x,b),v in REL[i].items()]}
why=collections.defaultdict(list)
for a,b,w in WHY: why[pid[a]].append(w)
for i,w in why.items(): persons[i]['why']=[[x,n] for x,n in collections.Counter(w).most_common()]
# possible marriages: same four names, several weddings in question or nothing else known
pl=0
for L in CG.values():
    W=[c for c in L if c['k']=='ehe']
    for c in L:
        if c['k']!='eltern': continue
        Q={pid[w['x']['id']]:w for w in W if 0<=c['o']-w['o']<=27 and pid[w['x']['id']]!=pid[c['x']['id']] and test(c,w)}
        for w in Q.values():
            for a,b in((c['x'],w['x']),(c['y'],w['y'])):
                for p,q in((pid[a['id']],pid[b['id']]),(pid[b['id']],pid[a['id']])):
                    if p==q: continue
                    o=persons[p].setdefault('ml',[]); z=[q,'möglich','Elternpaar der Taufe und Paar im Eherodel haben dieselben vier Namen'+('' if len(Q)==1 else f'; {len(Q)} solche Paare')]
                    if z not in o: o.append(z); pl+=1
# ---------- places ----------
PC=collections.defaultdict(lambda:[collections.Counter(),set()]); COL=collections.defaultdict(collections.Counter); MIT=collections.defaultdict(collections.Counter)      # column a place stands in; places named along with it
def pkey(s):
    s=re.sub(r"^(auf'?m|auf der|auf dem|auf|in der|im|in|zu|bei|an der|am|ob|unter|zum|zur|v|von)\s+",'',s.strip(),flags=re.I); return s
for m in M:
    for c,w in (('wohnort',m['w']),('heimat',m['o']),('ort',BY[m['e']]['ort'] if m['r'] in('kind','vater','mutter') and m['e'] in BY else '')):
        ks=[]
        for x in re.split(r'[,;]| bei | im | in (?=[A-ZÄÖÜ])| (?=(?:Paroch|Pfarrei|Pfr\.|Gde|Gmd)[a-zæ]*\.? )',w or ''):
            x=re.sub(r'^\s*(in )?(Paroch[a-zæ]*|Pfarrei|Pfr|Gde|Gmd)\.? (?=\S)','',x,flags=re.I); x=x.strip(); x=x[:1].upper()+x[1:] if c=='heimat' else x
            x=pkey(x); x=re.sub(r'^(K|Kg|Kh|KG|Kt|Ct|Gh|Bez|Amt)\.? .*','',x).strip(' .')
            k=re.sub(r'(.)\1',r'\1',base(x).replace('th','t').replace('y','i').replace('ck','k')).replace(' ','')
            if re.match(r'paroch|pfarrgen',k): continue                                   # «Parochiani»: people of the parish, no place
            if (len(k)>3 or len(k)==3 and not re.search(re.escape(x)+r'\.',w) or k=='ei') and re.match('[A-ZÄÖÜ]',x): PC[k][0][x]+=1; PC[k][1].add(pid[m['id']]); COL[k][c]+=1; ks.append(k)
        for a in ks:
            for b in ks:
                if a!=b: MIT[a][b]+=1
places=[{'k':k,'n':c.most_common(1)[0][0],'f':[a for a,_ in c.most_common(6)],'p':sorted(s)} for k,(c,s) in PC.items()]
places.sort(key=lambda x:-len(x['p']))
json.dump({k:[COL[k],MIT[k]] for k in PC},(ROOT/'readings/.orte.json').open('w'))
# ---------- output ----------
O=ROOT/'site/data'
def out(n,o): (O/n).write_text(json.dumps(o,ensure_ascii=False,separators=(',',':'))); print(n,(O/n).stat().st_size//1024,'KB')
pages={}
ent={}
def pg(k):
    b=H[k[:-2]]; pages[k]=[b['w'],b['h'],*b[k[-1]]]; return k
for e in E:
    ent[e['id']]=[e['t'],e['vol'],pg(e['k']),e['s'],e['nr'],e['iso'],e['y'],e['yq'],e['d'],e['x'],e['a'],e['box'],e['u'],[[pid[m['id']],m['r']] for m in e['ms']],e.get('taufe',''),[[pg(k),i] for L in e.get('reg',[]) for k,i in L],[e['ort'],e['cop'],e['bem'],int(e['str']),e.get('ix'),e['verk'],int(e['nv']),int(e['geb']),e['begr'],e['urs'],e.get('zwei',''),e['co']]]
for x in extra: ent[x['id']]=['r',x['vol'],pg(x['L'][0][0]),str(x['bs']),'','',x['y'],'reg','','',None,None,[],[[pid[m['id']],m['r']] for m in x['ms']],'',[[pg(k),i] for k,i in x['L']],['','','',0]]
index.sort(key=lambda r:(not base(r[2]),base(r[2]),base(r[1]),r[8]))
out('alias.json',{k:[e,pid[a],pid[b]] for k,(e,a,b) in ALIAS.items()}); out('persons.json',index); out('person.json',persons); out('entries.json',ent); out('pages.json',pages); out('places.json',places)
multi=sum(len({m['e'] for m in p['ms']})>1 for p in P.values())
stat={'eintraege':collections.Counter(e['t'] for e in E),'personen':len(P),'nur_register':sum(r[12]=='r' for r in index),'mehrfach':multi,'paare':len(CP),'halbseiten':len(raw),'baende':{v:[*VOL[v],sum(e['vol']==v for e in E)] for v in VOL},'jahre':collections.Counter(str(e['y']//10*10) for e in E if e['y']),'gruende':collections.Counter(w.split(':')[0].split(';')[0][:60] for *_,w in WHY)}
q={k:checks[k] for k in('zwei','tod','ehe','trautag')}; Z=[(BY[a],BY[b]) for a,b in checks['zwei'] if BY[a]['t']=='t']; q['vergleich']={'kinder':len(Z),'datum':sum(a['iso']==b['iso'] for a,b in Z),'nachname':sum(ssim(role(a,'kind')['n'],role(b,'kind')['n']) for a,b in Z)}
q['mass']=[[*map(str,k),n] for k,n in sorted(MEAS.items(),key=str)]
json.dump({'stat':stat,'q':q},(ROOT/'readings/.check.json').open('w'),ensure_ascii=False)
print(json.dumps(stat,ensure_ascii=False)); print({k:len(v) for k,v in q.items()}); print('mögliche Trauungen',pl)
