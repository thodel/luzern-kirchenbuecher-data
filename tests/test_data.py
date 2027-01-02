import json,sys,unittest
from datetime import date
from pathlib import Path
R=Path(__file__).resolve().parent.parent; sys.path.insert(0,str(R/'scripts'))
from names import fsim,ssim
D=lambda n:json.loads((R/'site/data'/f'{n}.json').read_text())
class Data(unittest.TestCase):
    @classmethod
    def setUpClass(c): c.P={r[0]:r for r in D('persons')}; c.X=D('person'); c.E=D('entries'); c.G=D('pages')
    def test_references(self):
        for k,e in self.E.items():
            self.assertIn(e[2],self.G)
            for p,_ in e[13]: self.assertIn(p,self.P,k)
            if e[14]: self.assertIn(e[14],self.E)
        for i,x in self.X.items():
            for _,b,ev in x['rel']: self.assertIn(b,self.P); self.assertTrue(all(v in self.E for v in ev))
    def test_genealogy(self):
        G=json.loads((R/'site/data/genealogy.json').read_text()); up=G['up']; born={p[0]:p[5] for p in json.loads((R/'site/data/persons.json').read_text())}; ids=set(born)
        self.assertTrue(G['roots'])
        for r in G['roots']: self.assertIn(r[0],ids); self.assertNotIn(r[0],up); self.assertGreaterEqual(r[4],3)
        tops={r[0] for r in G['roots']}
        for i,u in up.items():
            self.assertIn(i,ids); self.assertIn(u[1],('belegt','wahrscheinlich','möglich')); self.assertEqual(u[1]=='belegt',u[2] in 'vu')
            if u[2] in 'vu':                                                          # ages between parent and child are possible
                b,c=born.get(u[0],''),born.get(i,'')
                if b and c: self.assertTrue(15<=int(c[:4])-int(b[:4])<=75,(u[0],i))
            j,n=i,0
            while j in up: j=up[j][0]; n+=1; self.assertLess(n,40,i)      # no circle, every line ends at a progenitor
            self.assertIn(j,tops)
    def test_relations_are_mutual(self):
        back={'vater':'kind','mutter':'kind','partner':'partner','pate':'patenkind','patin':'patenkind'}
        for i,x in self.X.items():
            for r,b,_ in x['rel']:
                if r in back: self.assertTrue(any(q[0]==back[r] and q[1]==i for q in self.X[b]['rel']),(i,r,b))
    def test_no_cycles_or_absurd_lives(self):
        for i,x in self.X.items():
            par={b for r,b,_ in x['rel'] if r in('vater','mutter')}; kid={b for r,b,_ in x['rel'] if r=='kind'}
            self.assertFalse(par&kid,i); self.assertNotIn(i,par|kid)
            self.assertLessEqual(sum(r=='vater' for r,*_ in x['rel']),1,i); self.assertLessEqual(sum(r=='mutter' for r,*_ in x['rel']),1,i)
            p=self.P[i]
            if p[5] and p[7]: self.assertLessEqual(p[5][:4],p[7][:4],i)
            ya=[self.E[v[0]][6] for v in x['ev'] if v[1] in('vater','mutter') and self.E[v[0]][0]=='t' and self.E[v[0]][6]]; mo=any(v[1]=='mutter' for v in x['ev'])
            if ya: self.assertLessEqual(max(ya)-min(ya),30 if mo else 50,i)      # first to last child
            own=[self.E[v[0]][6] for v in x['ev'] if v[1] in('kind','braeutigam','braut','verstorben') and self.E[v[0]][6]]      # parents are still named when a child dies at ninety
            if own: self.assertLess(max(own)-min(own),100,i)
            if p[8] and p[9]: self.assertLess(p[9]-p[8],130,i)      # first and last mention, also as the parent of someone who died old
    def test_merges_carry_a_reason(self):
        for i,x in self.X.items():
            if len({v[0] for v in x['ev']})>1: self.assertTrue(x.get('why'),i)
    def test_no_transkribus_accounts(self):
        for f in [*(R/'site/data').glob('*.json'),*(R/'readings').glob('*')]:
            if f.is_file(): self.assertNotIn('@',f.read_text(),f.name)
    def test_books_confirm_each_other(self):
        q=json.loads((R/'site/data/quality.json').read_text())['q']; t=[x for x in q['trautag'] if x[1]]
        self.assertGreater(sum(x[2]==0 for x in t)/len(t),.93); self.assertGreater(sum(bool(x[2]) for x in q['ehe'])/len(q['ehe']),.75)
        two=[e for e in self.E.values() if e[1]==4 and e[0]=='t' and 1834<=e[6]<=1860]; self.assertGreater(sum(bool(e[16][10]) for e in two)/len(two),.8)
    def test_protected_years(self):
        self.assertLessEqual(max(e[6] or 0 for e in self.E.values()),1926)      # 100 years
        import re
        for i,e in self.E.items():                                              # an anniversary mass may name its year only in the text
            if e[0]=='j': self.assertFalse([y for y in re.findall(r'(?<!\d)(19\d\d)(?!\d)',json.dumps([e[4],e[5],e[8],e[9],e[16]])) if int(y)>1926],i)
        import subprocess
        G=subprocess.run(['git','-C',str(R),'ls-files','-co','--exclude-standard','readings'],capture_output=True,text=True,check=True).stdout.split(); self.assertGreater(len(G),5)
        for f in (R/g for g in G if g.endswith('.jsonl')):                                # nor may a reading that git would publish
            if 'geschuetzt' not in f.parts and 'argon' in f.parts: self.assertNotRegex('\n'.join(json.loads(l)['raw'] for l in f.read_text().splitlines()),r'(?<!\d)19(2[7-9]|[3-9]\d)(?!\d)')
    def test_places(self):
        L=D('places'); N={x['n']:x for x in L if x['typ']=='g'}; F={x['n']:x for x in L if x['typ']=='f'}; ks=[k for x in L for k in(x['k'],*x.get('a',[]))]
        self.assertEqual(len(ks),len(set(ks)))
        for n in('Luthern','Hergiswil','Zell','Willisau Land','Fischbach'): self.assertIn(n,N); self.assertNotIn(n,F)
        for n in('Hirsenegg','Ellbach','Moos','Guggi','Heimberg'): self.assertEqual(F[n]['gem'],'Luthern',n)
        K={k:x for x in L for k in(x['k'],*x.get('a',[]))}
        for k,n in {'hergiswilani':'Hergiswil','hergiswilanus':'Hergiswil','cantonebasiliensi':'Kanton Basel','zelensis':'Zell'}.items(): self.assertEqual(K[k]['n'],n)
        self.assertEqual(N['Hergiswil']['kt'],'LU')
        self.assertEqual(N['Stans']['kt'],'NW'); self.assertFalse([x['n'] for x in L if x['n'].startswith('Stanz')])
        for x in L:
            self.assertTrue(all(p in self.P for p in x['p']))
            if x['typ']=='f': self.assertEqual(bool(x['gem']),bool(x['wie'])); self.assertTrue(not x['gem'] or x['gem'] in N or x['gem']=='Willisau',x['n'])
    def test_no_page_images(self):
        s=(R/'.gitignore').read_text(); self.assertIn('site/img/',s)
    def test_one_birth_one_burial(self):
        for i,x in self.X.items():
            b={v[0] for v in x['ev'] if v[1]=='kind'}; d={v[0] for v in x['ev'] if v[1]=='verstorben'}
            self.assertLessEqual(len({self.E[k][5] for k in b}),2,i); q=[date.fromisoformat(self.E[k][5]).toordinal() for k in d if len(self.E[k][5])==10 and '-00' not in self.E[k][5]]; self.assertTrue(not q or max(q)-min(q)<=3,i)      # the same baptism can be entered four times
    def test_names(self):
        self.assertTrue(fsim('Peterhans','Peter Johannes') and fsim('Simeon','Simon') and ssim('Birrer','Birer') and fsim('Casparus','Caspar') and fsim('Joannes','Johann'))
        self.assertFalse(fsim('Hans','Peter') or ssim('Marti','Mori'))
if __name__=='__main__': unittest.main()
