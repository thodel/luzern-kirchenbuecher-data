import json,sys
from collections import Counter,defaultdict
for f in sys.argv[1:]:
    V=defaultdict(lambda:[Counter(),[],[],Counter(),[]])
    for l in open(f):
        d=json.loads(l);v=d['k'][5:10];c,bad,no,yr,nr=V[v];e=[]
        for z in d['raw'].split('\n'):
            if not z.strip() or z.startswith('```'): continue
            try:e.append(json.loads(z))
            except ValueError: bad.append((d['k'][-4:],z[:90]))
        c.update(x.get('typ') for x in e); c['Bilder']+=1
        if not e or not(e[-1].get('typ')=='ende' or e[0].get('leer') or e[0].get('buch')=='register'): no.append(d['k'][-4:])
        for x in e:
            if x.get('typ') in('tod','taufe','ehe'):
                y=(x.get('iso') or '0000')[:4]; yr[y]+=1
                if x.get('nr') and not x.get('gestrichen'): nr.append((y,str(x['nr']).strip('. ')))
    for v,(c,bad,no,yr,nr) in V.items():
        print(f,v,dict(c),'defekt',bad[:4],len(bad),'ohne Schluss',no[:8]); print('  Jahre',dict(sorted(yr.items())))
        Y=defaultdict(Counter)
        for y,n in nr:
            if n.isdigit():Y[y][int(n)]+=1
        print('  Lücken',{y:[n for n in range(1,max(c)+1) if n not in c][:8] for y,c in sorted(Y.items()) if y!='0000' and len(c)<max(c)}); print('  doppelt',{y:[n for n in c if c[n]>1][:6] for y,c in sorted(Y.items()) if max(c.values())>1})
