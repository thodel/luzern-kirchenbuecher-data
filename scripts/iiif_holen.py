"""Fetch page images through IIIF manifests (Presentation API 2 and 3). Standard library only.
usage: iiif_holen.py <parish>                 manifests of the parish in config/pfarreien.json
       iiif_holen.py <parish> --liste         only list the volumes (one request per manifest)
       iiif_holen.py <parish> --nur 484658    only this identifier (repeatable)
Options: --ziel FOLDER (default ~/Downloads/luzern/<parish>), --pause SECONDS (default 1.5), --max N images per volume
One request at a time. Finished images are skipped, so the script can be restarted. It stops when the server refuses (401, 403, 429)."""
import argparse,gzip,json,re,sys,time,urllib.error,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent; UA='iiif-holen/1.0 (research download, sequential)'
class Refused(Exception): pass
last=[0.]
def get(url,pause,tries=3):
    for n in range(tries):
        time.sleep(max(0,last[0]+pause-time.time()))
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':UA}),timeout=120) as r:
                b=r.read(); want=r.headers.get('Content-Length')
                if want and int(want)!=len(b): raise OSError(f'incomplete: {len(b)} of {want} bytes')
                return gzip.decompress(b) if b[:2]==b'\x1f\x8b' else b      # the archive compresses manifests unasked
        except urllib.error.HTTPError as e:
            if e.code in(401,403,429): raise Refused(f'{e.code} {e.reason}: {url}')
            if e.code<500 or n==tries-1: raise
        except OSError:
            if n==tries-1: raise
        finally: last[0]=time.time()
        time.sleep(5*(n+1))
def text(v):
    """labels: string, list, {'@value'} or {'de':[..]}"""
    if isinstance(v,dict): v=v.get('@value') or v.get('de') or next(iter(v.values()),'')
    if isinstance(v,list): return ' '.join(text(x) for x in v)
    return re.sub(r'<[^>]+>|\s+',' ',str(v or '')).strip()
def manifest(raw,url):
    try: return json.loads(raw)
    except ValueError: sys.exit(f'no manifest (JSON) at {url}\nanswer starts with: {raw[:200]!r}')
def image(body):
    """best address of an image resource: its image service in full size, else the resource itself"""
    if isinstance(body,list): body=body[0]
    if body.get('type')=='Choice' or 'default' in body: body=(body.get('items') or [body.get('default')])[0]
    s=body.get('service'); s=s[0] if isinstance(s,list) and s else s
    if s:
        i=(s.get('@id') or s.get('id')).rstrip('/'); v3='3' in str(s.get('type','')) or '/image/3' in str(s.get('@context',''))
        return f"{i}/full/{'max' if v3 else 'full'}/0/default.jpg"
    return body.get('@id') or body.get('id')
def canvases(m):
    if 'sequences' in m: return [(text(c.get('label')),image(c['images'][0]['resource'])) for s in m['sequences'][:1] for c in s['canvases'] if c.get('images')]
    return [(text(c.get('label')),image(c['items'][0]['items'][0]['body'])) for c in m.get('items',[]) if c.get('items') and c['items'][0].get('items')]
def main():
    a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('pfarrei'); a.add_argument('--liste',action='store_true'); a.add_argument('--nur',action='append'); a.add_argument('--ziel'); a.add_argument('--pause',type=float,default=1.5); a.add_argument('--max',type=int); a.add_argument('--config',default=ROOT/'config/pfarreien.json'); o=a.parse_args()
    if o.pause<1: a.error('--pause must be at least 1 second (crawl delay of the archive)')
    U=json.loads(Path(o.config).read_text())[o.pfarrei].get('manifeste') or a.error('no manifests in the configuration')
    if o.nur: U=[u for u in U if re.search(r'(\d+)\D*$',u)[1] in o.nur]
    Z=Path(o.ziel or Path.home()/'Downloads/luzern'/o.pfarrei).expanduser(); bad=0
    for u in U:
        i=re.search(r'(\d+)\D*$',u)[1]; raw=get(u,o.pause); m=manifest(raw,u); C=canvases(m); t=text(m.get('label'))
        meta={text(x.get('label')):text(x.get('value')) for x in m.get('metadata') or []}; sig=re.search(r'FA ?\d+/\d+(?:\.\d+)?',' '.join([t,*meta.values()]))
        name=sig[0].replace(' ','').replace('/','_').replace('FA','FA') if sig else 'id_'+i; print(f'{i}  {sig[0] if sig else "?":<14} {len(C):>4} images  {t[:110]}',flush=True)
        if o.liste: continue
        d=Z/name; d.mkdir(parents=True,exist_ok=True); (d/'manifest.json').write_bytes(raw); new=0
        for n,(l,url) in enumerate(C[:o.max],1):
            f=d/f'p{n:03d}.jpg'
            if f.exists(): continue
            try: b=get(url,o.pause)
            except Refused: raise
            except (OSError,urllib.error.HTTPError) as e:
                bad+=1; print('   FAIL',n,e,flush=True)
                if bad>=5: sys.exit('five failures, stopped')
                continue
            if b[:2]!=b'\xff\xd8': bad+=1; print('   FAIL',n,'not a JPEG',flush=True); continue
            tmp=f.with_suffix('.part'); tmp.write_bytes(b); tmp.rename(f); new+=1
            if new%25==0: print('  ',n,'/',len(C),flush=True)
        print(f'   {len(list(d.glob("p*.jpg")))} of {len(C)} in {d}',flush=True)
    print('done, failures:',bad)
if __name__=='__main__':
    try: main()
    except Refused as e: sys.exit(f'The server refuses access, stopped: {e}')
