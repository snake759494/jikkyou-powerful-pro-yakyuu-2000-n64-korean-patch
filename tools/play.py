"""play.py in.st out.st 이름 초 "명령 ..." [반복명령]  (in '-'=처음부터). 명령 a:25(누르고 25프레임) w100(기다림) down*3:10.
화면이 바뀔 때만 모아 shots/pl_이름_K.png(4x4). ROM=환경변수, STEP=1이면 명령마다 기록"""
import sys,time; sys.path.insert(0,'tools')
from emu import *
def mont(ims,p,cols=4):
    w,h=320,240; W=Image.new('RGB',(w*cols,h*((len(ims)+cols-1)//cols)))
    for i,m in enumerate(ims): W.paste(m.resize((w,h)),(i%cols*w,i//cols*h))
    W.save(p)
def small(im): return np.array(im.convert('L').resize((64,48))).astype(int)
def main(i,o,nm,sec,cmds='',rep='a:25'):
    cmds=cmds.split(); rep=rep.split(); e=Emu(os.environ.get('ROM','data/orig.z64')); e.run(1)
    if i!='-': e.load(open('out/'+i,'rb').read()); e.run(2)
    ims=[]; keys=[]; K=0; t0=time.time(); q=0; dif=float(os.environ.get('DIF','3'))
    def flush(f=False):
        nonlocal ims,K
        while len(ims)>=16 or (f and ims): mont(ims[:16],'shots/pl_%s_%d.png'%(nm,K)); ims=ims[16:]; K+=1
    while time.time()-t0<float(sec):
        if q<len(cmds): c=cmds[q]
        elif rep[0]=='end': break
        else: c=rep[(q-len(cmds))%len(rep)]
        q+=1
        if c[0]=='w' and c[1:].isdigit(): e.run(int(c[1:]))
        else:
            k,_,w=c.partition(':'); k,_,r=k.partition('*')
            for _ in range(int(r or 1)): e.press(k,3,int(w or 30))
        if not keys and e.frame>2400: print('화면 없음'); break
        if not e.last: continue
        im=e.image(); s=small(im)
        if s.max()<8: continue
        if (os.environ.get('STEP') and q<=len(cmds)) or all(np.abs(s-p).mean()>dif for p in keys[-12:]): keys.append(s); ims.append(im); flush()
    flush(True)
    if o!='-': open('out/'+o,'wb').write(e.save()); open('out/'+o+'.ram','wb').write(e.dump())
    print(nm,'명령',q,'그림',len(keys),'장',K+0,'프레임',e.frame,flush=True); os._exit(0)
if __name__=='__main__': main(*sys.argv[1:])
