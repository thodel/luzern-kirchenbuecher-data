"""Test reading of single pages with a Gemini model: one line per baptism. Billed per page, so a hard budget stops the run.
usage: GEMINI_API_KEY=... lies_gemini.py <seiten.json> <out.jsonl> <budget $> [key ...]     model: MODELL (default gemini-4-argon)"""
import base64,io,json,os,sys,time,urllib.error,urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Lock
from PIL import Image
M=os.environ.get('MODELL','gemini-4-argon'); PRICE={'gemini-4-argon':(4,20),'gemini-3.8-flash':(1.5,7.5)}[M]; KEY=os.environ['GEMINI_API_KEY']; RES=os.environ.get('AUFLOESUNG',''); NAM=os.environ.get('NAMEN',''); TAG=RES+('+namen' if NAM else '')
T=json.loads(Path(sys.argv[1]).read_text()); out=Path(sys.argv[2]); cap=float(sys.argv[3]); PR=Path(__file__).parent.parent/'prompts'; MT=int(os.environ.get('MAXTOKENS','3500')); J=int(os.environ.get('PARALLEL','3'))
L=[json.loads(l) for l in out.open()] if out.exists() else []; done={(x['k'],x['model'],x.get('res','')) for x in L}; st={'usd':sum(x['usd'] for x in L),'offen':0.}; lock=Lock(); MAX=.08 if MT<4000 else .2
def jpg(i):
    b=io.BytesIO(); i.save(b,'JPEG',quality=88); return {'inlineData':{'mimeType':'image/jpeg','data':base64.b64encode(b.getvalue()).decode()},**({'mediaResolution':{'level':'media_resolution_'+RES}} if RES else {})}
def one(x):
    if (x['k'],M,TAG) in done: return
    with lock:
        if st['usd']+st['offen']+MAX>cap: print('Budget: ausgelassen',x['k'],flush=True); return
        st['offen']+=MAX
    try:
        im=Image.open(x['bild']).convert('L'); W,H=im.size; n=max(2,round(H/W*1.55)); g=im.copy(); g.thumbnail((1500,1500)); P=[jpg(g)]
        for i in range(n): t=im.crop((0,max(0,int(H*(i/n-.03))),W,min(H,int(H*((i+1)/n+.03))))); s=min(1.6,2400/t.width); P.append(jpg(t.resize((int(t.width*s),int(t.height*s)),Image.LANCZOS)))
        body={'contents':[{'role':'user','parts':[{'text':((PR/x.get('prompt','kurz.md')).read_text()+(Path(NAM).read_text() if NAM else '')).replace('{ort}',x['ort']).replace('{schrift}',x['schrift'])}]+P}],'generationConfig':{'maxOutputTokens':MT,'thinkingConfig':{'thinkingLevel':'low'}}}
        r=urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{M}:generateContent',json.dumps(body).encode(),{'Content-Type':'application/json','x-goog-api-key':KEY}); t0=time.time(); a=json.load(urllib.request.urlopen(r,timeout=170))
        u=a['usageMetadata']; o=u.get('candidatesTokenCount',0)+u.get('thoughtsTokenCount',0); usd=(u['promptTokenCount']*PRICE[0]+o*PRICE[1])/1e6; c=(a.get('candidates') or [{}])[0]
        z={'k':x['k'],'model':M,'res':TAG,'raw':''.join(p.get('text','') for p in c.get('content',{}).get('parts',[]) if not p.get('thought')),'ende':c.get('finishReason'),'ein':u['promptTokenCount'],'aus':u.get('candidatesTokenCount',0),'denken':u.get('thoughtsTokenCount',0),'usd':round(usd,5),'s':round(time.time()-t0)}
        with lock: st['usd']+=usd; out.open('a').write(json.dumps(z,ensure_ascii=False)+'\n'); print(x['k'],z['ende'],z['ein'],z['aus'],z['denken'],f"{usd:.3f} $, zusammen {st['usd']:.3f} $, {z['s']} s",flush=True)
    except urllib.error.HTTPError as e: print('FEHLER',x['k'],e.code,e.read()[:300],flush=True)
    except Exception as e: print('FEHLER',x['k'],repr(e)[:200],flush=True)
    finally:
        with lock: st['offen']-=MAX
K=set(sys.argv[4:])
with ThreadPoolExecutor(J) as ex: list(ex.map(one,[x for x in T if not K or x['k'] in K]))
