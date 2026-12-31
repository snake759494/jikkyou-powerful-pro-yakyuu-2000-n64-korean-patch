"""fin.py 상태 이름 초 선공점 후공점 [끝상태] : 시합을 9회 2아웃으로 만들어 끝내고 뒤 화면을 봄. 서로 다른 화면만 shots/rm_이름_K.png, 낱장 shots/rmf"""
import sys,os,time; sys.path.insert(0,'tools')
from emu import *
from PIL import Image,ImageDraw
import numpy as np
st,nm,sec,A,B=sys.argv[1:6]; sec=float(sec); A=int(A); B=int(B)
e=Emu(os.environ.get('ROM','out/t.z64')); e.run(1); e.load(open('out/'+st,'rb').read()); e.run(2); I=[]; H=[]; t0=time.time()
rb=lambda a:(int(e.ram[(a&0x7fffff)//4])>>(24-8*(a&3)))&255
os.makedirs('shots/rmf',exist_ok=True); n=0; EN=int(os.environ.get('EN','9')); pv=None
def cheat():
    if 2<=rb(0x19df28)<EN: e.wr(0x8019df28,bytes([EN]))
    if rb(0x19df3b)<2: e.wr(0x8019df3b,bytes([2]))
    
    if rb(0x19df28)>=2: e.wr(0x8019cedb,bytes([A])); e.wr(0x8019ca6f,bytes([B]))
import random; random.seed(int(os.environ.get('SEED','1')))
def mv(): e.press(random.choice(['a','a','a','left','right','down','up','b']),3,20)
STOP=float(os.environ.get('STOP','40'))
while time.time()-t0<sec and len(I)<144:
    if time.time()-t0<STOP and 1<=rb(0x19df28)<=EN and rb(0x19df3b)<3: cheat()
    mv() ; n+=1; im=e.image(); s=np.array(im.convert('L').resize((80,60),2)).astype('i2')
    if s.max()<9: continue
    if not any((np.abs(s-h)>24).mean()<.04 for h in H[-60:]): H.append(s); im.save('shots/rmf/%s_%d.png'%(nm,len(I))); I.append(im.resize((256,192)))
for p in range(0,len(I),36):
    q=I[p:p+36]; M=Image.new('RGB',(6*258,-(-len(q)//6)*194)); D=ImageDraw.Draw(M)
    for i,im in enumerate(q): M.paste(im,(i%6*258,i//6*194)); D.text((i%6*258+2,i//6*194+1),str(p+i),fill=(255,0,255))
    M.save('shots/rm_%s_%d.png'%(nm,p//36))
if len(sys.argv)>6: open('out/'+sys.argv[6],'wb').write(e.save())
print(nm,len(I),e.frame); os._exit(0)
