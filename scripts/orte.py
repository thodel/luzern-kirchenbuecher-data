"""Splits site/data/places.json into municipalities and farms or fields, and gives a farm its municipality as far as that can be told.
typ  g municipality or parish, f farm, field, house, r canton, country, region
gem  municipality of a farm; wie: text (an entry names both), karte (swissNAMES3D has the name in the municipality of the parish),
     stamm (house, field or short form of a farm known there), dorf (part of the village or institution) or nothing: then it stands apart, most likely in the parish, and «auch» lists neighbours in which the name occurs today"""
import csv,json,re,collections,sys
from common import ROOT
from names import base,lev
HOME='Luthern'
def sk(s):
    """skeleton of a place name: spellings of the 17th to 21st centuries fall together"""
    s=s.lower().replace('ÿ','y').replace('ß','ss').replace('ſ','s').replace('ä','a').replace('æ','a').replace('hinder','hinter'); s=re.sub('üö|üe|ue|uo|ü','u',s).replace('ö','o').replace('sch','s'); s=base(s).replace('-',' ')
    s=re.sub(r'(?<=[aeiou])h(?!a?u+s)','',s); s=re.sub('eu|au(?=s+\\b)','u',s).replace('ie','i'); s=re.sub('c(?!h)','k',s).replace('kk','k').replace('th','t').replace('y','i').replace('ck','k').replace('dt','t').replace('tz','z').replace('ei','i'); s=re.sub(r'(.)\1',r'\1',s)
    s=re.sub(r's? ?(hus(li)?)\b',r'\1',s); s=re.sub(r'en\b','e',s)
    s=re.sub(r'(bul|bil|buel|bel)\b','bul',s); s=re.sub(r'^p','b',s); return s
POS=r'^(unter|ober|mit+el|mit+ler|hinter|vorder|vor|auser|inner|neu|alt|gros|klein|chli)(er|e|es|ist|st|s)?\b ?|\b (unter|ober|mit+ler|hinter|vorder|ob|unt|mit+l?)(er|e|es)?$'
def forms(s): a=sk(s); b=re.sub(POS,'',a).strip(); return {x.replace(' ','') for x in(a,b) if len(x)>1}
def key(s): return re.sub(r'(.)\1',r'\1',base(re.sub(r'\s*\(\w\w\)$| bei .*| im .*','',s)).replace('th','t').replace('y','i').replace('ck','k')).replace(' ','').replace('-','')
G=json.load((ROOT/'config/ref/gemeinden.json').open()); LU={}; CH={}
for n,k in G['gemeinden']:
    z=re.sub(r'\s*\(\w\w\)$| bei .*','',n); (LU if k=='LU' else CH).setdefault(key(n),z)
EXTRA=G['pfarreien']; DORF={key(n) for n in G['dorf']['luthern']}; REG={key(n) for n in G['regionen']}; TOWNS={*G['staedte'],*(re.sub(r'\s*\(\w\w\)$| bei .*','',r['gemeinde']) for r in csv.DictReader((ROOT/'config/ref/flurnamen.csv').open()))}; ALIAS=G['schreibungen']
for n in EXTRA: LU.setdefault(key(n),n)
RF=G['regionsformen']; AT=collections.defaultdict(set); NEAR=collections.defaultdict(float)
R=list(csv.DictReader((ROOT/'config/ref/flurnamen.csv').open())); H=[(int(r['x']),int(r['y'])) for r in R if r['gemeinde']==HOME]; cx,cy=[sum(v)/len(H) for v in zip(*H)]
for r in R:
    if ((int(r['x'])-cx)**2+(int(r['y'])-cy)**2)**.5<12000:
        for f in forms(r['name']): AT[f].add(re.sub(' bei .*','',r['gemeinde']).replace(' (LU)',''))
NEARBY={re.sub(r'\s*\(\w\w\)$| bei .*','',r['gemeinde']) for r in R}|{'Willisau'}
HOMEF=sorted(f for f,g in AT.items() if HOME in g)
L=json.load((ROOT/'site/data/places.json').open()); C=json.load((ROOT/'readings/.orte.json').open())
HOUSE='hus husli huse hs h wid widli wide w sur matli matel m mule sage alhus althus ob ober unt unter hint hinter vord vorder mit mitler auser sup neuhus nuhus neuh nuh neu nu alt'.split()
def stems(s):
    """names of farms a house or field can be called after"""
    a={sk(s).replace(' ','')}; m=re.match(r'(.{2,}?)[ .-]*(?:h[aäuü]+[sß]+(?:l[ie]*)?|hs|h)\.?$',s.strip(),re.I)      # split before the spelling rules join «Ellbach» and «hüsli»
    if m: a|={sk(m[1]).replace(' ',''),sk(re.sub('s$','',m[1])).replace(' ','')}
    a={x for x in a if len(x)>=3}
    for _ in 1,2: a|={b for x in a for h in HOUSE if x.endswith(h) for b in(x[:-len(h)],x[:-len(h)].removesuffix('s')) if len(b)>=3}
    return a
def gemeinde(x):
    """canonical municipality a name stands for, or None"""
    col=C[x['k']][0]; n=sum(col.values()); von=col.get('heimat',0)/n; names=[x['n']]
    k=x['k'].replace('-','')
    if k in ALIAS: return ALIAS[k]
    if k in RF: return None
    y=key(re.sub(r'^((alias )?ex|civis|patritius) | oriund\w+$','',x['n'],flags=re.I))                                  # «Ex Romos oriundus», «Civis Lucernensis», «Hergiswilani»
    if y!=k and '(' not in x['n'] and (y in ALIAS or y in LU): return {**LU,**ALIAS}[y]
    m=re.fullmatch(r'(.{3,}?)i?(an(us|a|i|o|ae|am|um|is)|ens(is|i|em|e|es|ium))',y)
    if m and m[1] in G['lateinstaemme']: return G['lateinstaemme'][m[1]]
    m=re.match(r'(.{3,}?)[ ,]*\(?\b(?:K[at]?n?t?|C[at]?n?t?|[CK]anton(?:is|[es])?|Bez|District)\b\.? ',x['n']+' ',re.I)                 # «Schwanden Kt. Glarus»
    if m and key(m[1]) in {**CH,**LU,**ALIAS}: return {**LU,**CH,**ALIAS}[key(m[1])]
    if k in LU: return LU[k] if von>=.2 or not forms(x['n'])&set(HOMEF) else None
    if von>=.5 and len(k)>=5:
        H=[v for q,v in LU.items() if q.startswith(k)]
        if len(set(H))==1: return H[0]
        H=[v for q,v in LU.items() if len(q)>=6 and abs(len(q)-len(k))<=1 and lev(q,k)<=1]
        if len(set(H))==1: return H[0]
    # elsewhere: place of origin, a town, or a birthplace whose name nobody around Luthern shares; a mere dwelling can be a farm
    if k in CH and (von>=.2 or CH[k] in TOWNS or len(k)>=4 and 0<col.get('ort',0)<=6 and key(HOME) not in C[x['k']][1] and not any(f in AT for f in forms(x['n']))) and not forms(x['n'])&set(HOMEF): return CH[k]
if __name__=='__main__':
    g={x['k']:gemeinde(x) for x in L}; out=[]; M={}
    for x in L:
        v=g[x['k']]
        if not v: continue
        if v not in M: M[v]={**x,'n':v,'typ':'g','a':[],'p':set(x['p']),'f':list(x['f'])}; out.append(M[v])
        else: M[v]['a'].append(x['k']); M[v]['p']|=set(x['p']); M[v]['f']+=[f for f in x['f'] if f not in M[v]['f']]
    RM={}
    for x in L:                                            # cantons and countries under one name
        v=None if g[x['k']] else RF.get(x['k'].replace('-',''))
        if not v: continue
        g[x['k']]='='+v
        if v not in RM: RM[v]={**x,'n':v,'typ':'r','a':[],'p':set(x['p']),'f':list(x['f'])}; out.append(RM[v])
        else: RM[v]['a'].append(x['k']); RM[v]['p']|=set(x['p']); RM[v]['f']+=[f for f in x['f'] if f not in RM[v]['f']]
    for x in RM.values(): x['p']=sorted(x['p'])
    test=collections.Counter(); st=collections.Counter()
    for x in L:
        if g[x['k']]: continue
        t=collections.Counter()
        for k,n in C[x['k']][1].items():
            if g.get(k) and g[k][0]!='=': t[g[k]]+=n
        F=forms(x['n']); at=set().union(*(AT.get(f,set()) for f in F)); n=sum(C[x['k']][0].values()); home=HOME in at
        if not home:
            s=max(F,key=len,default=""); home=len(s)>=5 and any(f.startswith(s) for f in HOMEF) or len(s)>=7 and any(abs(len(f)-len(s))<=1 and lev(f,s)<=1 for f in HOMEF)
        top=t.most_common(1)[0] if t else None; k=key(x['n']); z=re.search(r' (?:zu|in|bei|bey) (\S+)$',x['n']); z=z and (ALIAS.get(key(z[1])) or LU.get(key(z[1])))
        if re.match(r'Luthern \(.',x['n']): z=HOME
        if k in REG or re.search(r'^(C|Ct|Kt)\b\.?|\b([CK]antons?|Cantonis)\b',x['n'],re.I): out.append({**x,'typ':'r'}); st['Region']+=1; continue
        if z: q=(z,'text')
        elif k in DORF or re.match(r'(Pag(o|us)|Inferiori Pago|Superiori Pago)\b',x['n']): q=(HOME,'dorf')
        elif top and top[0]!=HOME and top[0] in NEARBY and (top[1]*2>=n or not home and top[1]>=2): q=(top[0],'text')
        elif top and top[0]==HOME: q=(HOME,'text')
        elif home: q=(HOME,'karte')
        else: q=('','')
        if top: test['Karte Luthern' if home else 'Karte '+(next(iter(at)) if len(at)==1 else 'mehrere' if at else 'nichts'),'Text '+top[0] if top[0] in(HOME,) or home else 'Text gleich' if at=={top[0]} else 'Text anders' ]+=1
        st[q[1] or 'offen']+=1; o={**x,'typ':'f','gem':q[0],'wie':q[1]}
        if not q[0] and at: o['auch']=sorted(at)[:4]
        out.append(o)
    known={f for o in out if o['typ']=='f' and o['gem']==HOME and o['wie']!='dorf' and len(o['p'])>1 for f in forms(o['n'])}|set(HOMEF); long=[f for f in known if len(f)>=7]
    for o in out:                                          # houses and fields called after a farm, short forms, slips of one letter
        if o['typ']!='f' or o['gem']: continue
        F=forms(o['n']); s=max(F,key=len,default='')
        if stems(o['n'])&known or F&known or len(s)>=5 and any(f.startswith(s) for f in known) or len(s)>=7 and any(abs(len(f)-len(s))<=1 and lev(f,s)<=1 for f in long): o['gem'],o['wie']=HOME,'stamm'; o.pop('auch',None); st['stamm']+=1; st['offen']-=1
    KT=collections.defaultdict(set)
    for n,c in G['gemeinden']+G['frueher']: KT[key(re.sub(' am .*| an der .*| im .*','',n))].add(c)
    for x in M.values():
        x['p']=sorted(x['p']); x['f']=x['f'][:10]; c=KT.get(key(x['n']),())
        if len(c)==1 and c!={'LU'}: x['kt']=next(iter(c))                                                    # canton, where the name is unambiguous
        elif len(c)>1 and 'LU' in c and x['n'] in NEARBY and ' ' not in x['n'] and len(x['p'])>=10: x['kt']='LU'
    out.sort(key=lambda x:-len(x['p'])); (ROOT/'site/data/places.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')))
    print(len(M),'Gemeinden;',dict(st)); print({' / '.join(k):n for k,n in test.most_common(14)})
