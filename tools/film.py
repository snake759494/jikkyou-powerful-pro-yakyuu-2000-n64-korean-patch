"""필름: python tools/film.py 상태|- 출력 간격 장수 ["앞 명령"] ["장마다 누를 명령"] [끝상태] : 일정 간격 화면을 한 장에(240폭)"""
import sys,os; sys.path.insert(0,'tools')
from emu import *
from PIL import Image,ImageDraw
def do(e,cs):
    for c in cs.split():
        if c[0]=='w' and c[1:].isdigit(): e.run(int(c[1:])); continue
        k,_,w=c.partition(':'); k,_,r=k.partition('*')
        for _ in range(int(r or 1)): e.press(k,3,int(w or 30))
if __name__=='__main__':
    a=sys.argv; e=Emu(os.environ.get('ROM','out/ko.z64')); e.run(1)
    if a[1]!='-': e.load(open('out/'+a[1],'rb').read()); e.run(2)
    st,n=int(a[3]),int(a[4]); do(e,a[5] if len(a)>5 else ''); I=[]
    for i in range(n): e.run(st); I.append(e.image().resize((240,180)) if e.last else Image.new("RGB",(240,180))); do(e,a[6] if len(a)>6 else '')
    c=6; M=Image.new('RGB',(c*242,-(-n//c)*182)); D=ImageDraw.Draw(M)
    for i,p in enumerate(I): M.paste(p,(i%c*242,i//c*182)); D.text((i%c*242+2,i//c*182+2),str(i),fill=(255,0,255))
    M.save('shots/'+a[2])
    if len(a)>7: open('out/'+a[7],'wb').write(e.save())
    os._exit(0)
