"""PDF from the reading room of the Staatsarchiv Luzern -> one crop of the open book per image.
usage: seiten.py <pdf or folder of p001.jpg ...> <folder> <key>      writes <folder>/half/<key>_pNNN.jpg, <folder>/<key>.json and <folder>/<key>_schnitt.jpg"""
import json,sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np,pymupdf
from PIL import Image,ImageDraw,ImageOps
PDF,OUT,KEY=sys.argv[1],Path(sys.argv[2]),sys.argv[3]; (OUT/'half').mkdir(parents=True,exist_ok=True)
def run(v,lim):
    """longest run of rows or columns above the limit, small gaps allowed"""
    best=(0,0); a=None; gap=0
    for i,x in enumerate(list(v>lim)+[False]*9):
        if x: a=i if a is None else a; end=i; gap=0
        elif a is not None:
            gap+=1
            if gap>8:
                if end-a>best[1]-best[0]: best=(a,end)
                a=None
    return best
def one(i):
    if Path(PDF).is_dir(): im=Image.open(Path(PDF)/f'p{i+1:03d}.jpg').convert('L')
    else:
        d=pymupdf.open(PDF); L=d[i].get_images(full=True)
        if not L: return i+1,None,None
        b=max(L,key=lambda x:x[2]*x[3]); px=pymupdf.Pixmap(d,b[0]); im=Image.frombytes('L' if px.n==1 else 'RGB',(px.width,px.height),px.samples).convert('L')
    W,H=im.size; s=400/W; a=np.asarray(im.resize((400,int(H*s)),Image.BOX)); m=a>max(150,np.percentile(a,97)*.84)
    y0,y1=run(m[:,60:340].mean(1),.4)
    if y1-y0<60: return i+1,(W,H),None
    x0,x1=run(m[y0:y1].mean(0),.4); o=7
    box=[int(max(0,x0-o)/s),int(max(0,y0-o)/s),int(min(400,x1+o)/s),int((y1+o)/s)]
    ImageOps.autocontrast(im.crop(box),cutoff=1).save(OUT/'half'/f'{KEY}_p{i+1:03d}.jpg',quality=90); return i+1,(W,H),box
if __name__=='__main__':
    n=max(int(f.stem[1:]) for f in Path(PDF).glob('p*.jpg')) if Path(PDF).is_dir() else len(pymupdf.open(PDF))
    with ProcessPoolExecutor(4) as ex: r=list(ex.map(one,range(n)))
    (OUT/f'{KEY}.json').write_text(json.dumps({f'{KEY}_p{i:03d}':{'bild':w,'buch':b} for i,w,b in r if w}))
    F=sorted((OUT/'half').glob(f'{KEY}_p*.jpg')); sh=Image.new('L',(8*240,((len(F)+7)//8)*175),255)
    for j,f in enumerate(F): im=Image.open(f); im.thumbnail((236,158)); sh.paste(im,(j%8*240,j//8*175+13)); ImageDraw.Draw(sh).text((j%8*240,j//8*175),f.stem[-4:],fill=0)
    sh.save(OUT/f'{KEY}_schnitt.jpg'); print(n,'Seiten,',len(F),'Ausschnitte; ohne Buch:',[i for i,w,b in r if not b])
