"""ramwatch.py 롬 상태 이름 초 씨앗 [무게] [먼저 누를 키들] : 무작위로 돌아다니며 커진 파일이 메모리에서 끝까지 온전한지 감시. out/rw_이름.txt"""
import sys,os,time,random,re,struct; sys.path.insert(0,'tools')
from emu import *; import klz,numpy as np
from lib import FS
ROM,st,nm,sec,sd=sys.argv[1:6]; W=sys.argv[6] if len(sys.argv)>6 else 'a8 left1 right1 down1 start1'; pre=sys.argv[7].split() if len(sys.argv)>7 else []
random.seed(int(sd)); K=[k for w in W.split() for k,n in re.findall(r'([a-z_]+)(\d+)',w) for _ in range(int(n))]
rom=open(ROM,'rb').read(); G={}
for n in range(29,len(FS)):
    a,sz,c=struct.unpack_from('>III',rom,0x31a94+n*8); L=sz&0x7fffffff
    if L!=len(FS[n]): F=bytes(klz.dec(rom[a:c]))[:L] if sz>>31 else rom[a:a+L]; G[n]=F
e=Emu(ROM); e.run(1); e.load(open('out/'+st,'rb').read()); e.run(30)
for k in pre: e.run(4,keys=k); e.run(20)
S={}; t0=time.time(); it=0
while time.time()-t0<float(sec):
    e.press(random.choice(K),3,16); it+=1
    if it%5: continue
    m=np.array(e.ram,dtype='u4').astype('>u4').tobytes()
    for n,F in G.items():
        q=len(FS[n])//2&~63   # 가운데 조각으로 찾기
        k=m.find(F[q:q+64])
        if k<q: continue
        k-=q; d=np.frombuffer(m[k:k+len(F)],'u1'); g=np.frombuffer(F[:len(d)],'u1'); z=np.flatnonzero(d!=g); r=S.setdefault((n,k),[0,0,0,None])
        r[0]+=1
        if len(z)==0: r[1]+=1
        elif z[0]>=q: r[2]+=1; r[3]=(int(z[0]),int(z[-1]),e.frame)
with open('out/rw_%s.txt'%nm,'w',encoding='utf8') as f:
    for (n,k),r in sorted(S.items(),key=lambda t:t[0][1]): f.write('%s %06x-%06x 파일%d 원%d 새%d 본횟수%d 온전%d 뒤만깨짐%d %s\n'%(nm,k,k+len(G[n]),n,len(FS[n]),len(G[n]),*r))
print(nm,e.frame); os._exit(0)
