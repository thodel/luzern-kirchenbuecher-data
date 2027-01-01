"""Recut images where only one half of the book was found: take left and right edge from the nearest good images.
usage: nachschnitt.py <pdf> <folder> <key> <image numbers ...>"""
import json,sys
from pathlib import Path
from statistics import median
import pymupdf
from PIL import Image,ImageOps
pdf,out,key=sys.argv[1],Path(sys.argv[2]),sys.argv[3]; N=[int(x) for x in sys.argv[4:]]
f=out/f'{key}.json'; J=json.loads(f.read_text()); d=pymupdf.open(pdf)
W=median(b['buch'][2]-b['buch'][0] for b in J.values() if b['buch'])
good={int(k[-3:]):b for k,b in J.items() if b['buch'] and .85<(b['buch'][2]-b['buch'][0])/W<1.25 and int(k[-3:]) not in N}
for n in N:
    k=f'{key}_p{n:03d}'; size=J[k]['bild']; near=[good[m]['buch'] for m in sorted((m for m in good if good[m]['bild'][0]/size[0]>.9 and good[m]['bild'][0]/size[0]<1.1),key=lambda m:abs(m-n))[:6]]
    b=J[k]['buch'] or near[0]; o=90
    box=[max(0,min(b[0],int(min(x[0] for x in near))-o)),max(0,min(b[1],int(median(x[1] for x in near)))),min(size[0],max(b[2],int(max(x[2] for x in near))+o)),min(size[1],max(b[3],int(median(x[3] for x in near))))]
    L=max(d[n-1].get_images(full=True),key=lambda x:x[2]*x[3]); px=pymupdf.Pixmap(d,L[0]); im=Image.frombytes('L' if px.n==1 else 'RGB',(px.width,px.height),px.samples).convert('L')
    ImageOps.autocontrast(im.crop(box),cutoff=1).save(out/'half'/f'{k}.jpg',quality=90); J[k]['buch']=box; J[k]['nachgeschnitten']=True
f.write_text(json.dumps(J)); print(key,N)
