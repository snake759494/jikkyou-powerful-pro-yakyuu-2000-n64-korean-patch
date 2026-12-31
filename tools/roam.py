"""무작위로 돌아다니며 새 화면만 모으기: python tools/roam.py 상태 이름 초 씨앗 [무게 "a6 left1 right1 down1 b0"] [끝상태] -> shots/rm_이름_K.png (6열 256폭)"""
import sys,os,time,random; sys.path.insert(0,'tools')
from emu import *; from film import do
from PIL import Image,ImageDraw
import numpy as np,re
st,nm,sec,seed=sys.argv[1],sys.argv[2],float(sys.argv[3]),int(sys.argv[4]); W=sys.argv[5] if len(sys.argv)>5 else 'a8 left1 right1 down1'; MAX=int(os.environ.get('MAX','96'))
random.seed(seed); K=[k for w in W.split() for k,n in re.findall(r'([a-z_]+)(\d+)',w) for _ in range(int(n))]
e=Emu(os.environ.get('ROM','out/ko.z64')); e.run(1); e.load(open('out/'+st,'rb').read()); e.run(2); do(e,os.environ.get('PRE',''))
I=[]; H=[]; t0=time.time(); log=[]; pv=None; wait=int(os.environ.get('W','14')); same=0
os.makedirs('shots/rmf',exist_ok=True)
def keep(im): im.save('shots/rmf/%s_%d.png'%(nm,len(I))); I.append((im.resize((256,192)),e.frame))
def sig(im): return np.array(im.convert('L').resize((80,60),2)).astype(np.int16)
while time.time()-t0<sec and len(I)<MAX:
    k=random.choice(K); e.press(k,3,wait); im=e.image(); s=sig(im)
    if pv is not None and np.abs(s-pv).mean()<1.2: # 멈춘 화면
        if not any((np.abs(s-h)>24).mean()<.012 for h in H[-60:]): H.append(s); keep(im)
    else: # 아직 움직임: 조금 더 기다림
        e.run(8); im=e.image(); s2=sig(im)
        if np.abs(s-s2).mean()<1.2 and not any((np.abs(s2-h)>24).mean()<.012 for h in H[-60:]): H.append(s2); keep(im)
        s=s2
    pv=s
for p in range(0,len(I),36):
    q=I[p:p+36]; M=Image.new('RGB',(6*258,-(-len(q)//6)*194)); D=ImageDraw.Draw(M)
    for i,(im,f) in enumerate(q): M.paste(im,(i%6*258,i//6*194)); D.text((i%6*258+2,i//6*194+1),str(p+i),fill=(255,0,255))
    M.save('shots/rm_%s_%d.png'%(nm,p//36))
if len(sys.argv)>6: open('out/'+sys.argv[6],'wb').write(e.save())
print(nm,len(I),'장',e.frame,'프레임'); os._exit(0)
