"""Names of farms, hamlets and fields around a parish from swissNAMES3D (swisstopo, open data), each with its municipality in the boundaries of 2000,
that is before Willisau Stadt and Willisau Land were joined.
usage: flurnamen_holen.py <x0> <y0> <x1> <y1> (km, LV95)  ->  config/ref/flurnamen.csv      Luthern: 2624 1196 2656 1230"""
import csv,json,sys,time,urllib.parse,urllib.request
from concurrent.futures import ThreadPoolExecutor
from common import ROOT
B='https://api3.geo.admin.ch/rest/services/api/MapServer/identify?'
def ask(layer,env,off=0,**k):
    q=dict(geometryType='esriGeometryEnvelope',geometry=','.join(map(str,env)),layers='all:'+layer,tolerance=0,mapExtent='0,0,100,100',imageDisplay='100,100,100',sr=2056,lang='de',limit=200,offset=off,geometryFormat='geojson',returnGeometry='true',**k)
    for n in range(4):
        try: return json.load(urllib.request.urlopen(B+urllib.parse.urlencode(q),timeout=40))['results']
        except Exception:
            if n==3: raise
            time.sleep(2*n+1)
def rings(g): return [r for p in ([g['coordinates']] if g['type']=='Polygon' else g['coordinates']) for r in p]
def inside(x,y,R):
    c=False
    for r in R:
        for (x0,y0,*_),(x1,y1,*_) in zip(r,r[1:]):
            if (y0>y)!=(y1>y) and x<(x1-x0)*(y-y0)/(y1-y0)+x0: c=not c
    return c
def tile(t):
    o=[];off=0
    while True:
        R=ask('ch.swisstopo.swissnames3d',(t[0]*1000,t[1]*1000,t[0]*1000+2000,t[1]*1000+2000),off); o+=R; off+=200
        if len(R)<200: return o
if __name__=='__main__':
    x0,y0,x1,y1=map(int,sys.argv[1:]); G={}
    for a in range(x0,x1,8):
        for b in range(y0,y1,8):
            for r in ask('ch.swisstopo.swissboundaries3d-gemeinde-flaeche.fill',(a*1000,b*1000,a*1000+8000,b*1000+8000),timeInstant=2000):
                p=r['properties']
                if p.get('objektart',11)==11: G[p['gde_nr']]=(p['gemname'],p['kanton'],r['bbox'],rings(r['geometry']))
    print(len(G),'Gemeinden',sorted(g[0] for g in G.values())[:60],flush=True)
    with ThreadPoolExecutor(4) as ex: N={r['id']:r for L in ex.map(tile,[(a,b) for a in range(x0,x1,2) for b in range(y0,y1,2)]) for r in L}
    out=set()
    for r in N.values():
        p=r['properties']; b=r['bbox']
        if b[2]-b[0]>6000 or b[3]-b[1]>6000: continue
        x,y=(b[0]+b[2])/2,(b[1]+b[3])/2; m=next((g for g in G.values() if g[2][0]<=x<=g[2][2] and g[2][1]<=y<=g[2][3] and inside(x,y,g[3])),None)
        if m and p.get('name'): out.add((p['name'],p.get('objektart') or p.get('objektklasse') or '',m[0],m[1],round(x),round(y)))
    (ROOT/'config/ref').mkdir(exist_ok=True)
    with (ROOT/'config/ref/flurnamen.csv').open('w',newline='') as f: w=csv.writer(f); w.writerow('name art gemeinde kanton x y'.split()); w.writerows(sorted(out))
    print(len(N),'Namen,',len(out),'mit Gemeinde')
