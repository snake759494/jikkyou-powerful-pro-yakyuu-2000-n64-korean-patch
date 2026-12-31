"""원래 로고는 그대로 두고 그 아래에 작은 한글 자막: 타이틀(파일 337 그림 5, 저작권 표시 아래)과 경기 화면 로고(파일 41)"""
import struct
import numpy as np
from PIL import Image,ImageDraw,ImageFont
def mask(t,ttf,sz,w,y):
    F=ImageFont.truetype('fonts/%s.ttf'%ttf,sz); m=Image.new('1',(w,16)); d=ImageDraw.Draw(m); d.fontmode='1'; d.text(((w-int(F.getlength(t)))//2,y),t,font=F,fill=1); return np.array(m)
def outline(m):
    p=np.pad(m,1); o=np.zeros_like(p)
    for dy in(-1,0,1):
        for dx in(-1,0,1): o|=np.roll(np.roll(p,dy,0),dx,1)
    return np.where(m,1,np.where(o[1:-1,1:-1],2,0)).astype(np.uint8)
def grow(f,n,t,ttf,sz,y,white,black,e8,row):
    """row 줄에서 시작해 맨 아래까지 닿는 조각을 16줄 늘리고 자막을 넣는다"""
    from ms import find
    m=find(bytes(f))[n]; E=m[4]; low=max(e[6]+e[3] for e in E); L=[(j,e) for j,e in enumerate(E) if e[6]+e[3]==low]; x0=min(e[5] for _,e in L); x1=max(e[5]+e[2] for _,e in L)
    g=outline(mask(t,ttf,sz,x1-x0,y)); g=np.where(g==1,white,np.where(g==2,black,0)).astype(np.uint8)
    for j,e in L:
        p,fl,W,H=e[:4]; assert fl==0; s=W*H if e8 else W*H//2; q=g[:,e[5]-x0:e[5]-x0+W]
        while len(f)&15!=8: f.append(0)
        o=len(f); f+=bytes(f[p:p+s])+(q if e8 else (q[:,0::2]<<4)|q[:,1::2]).astype(np.uint8).tobytes()
        a=m[0]+12+12*j; f[a+1:a+4]=o.to_bytes(3,'big'); assert f[a+6]==H; f[a+6]=H+16
    while len(f)&15: f.append(0)
def patch(n,b):
    f=bytearray(b)
    if n==337: grow(f,5,'실황 파워풀 프로야구 2000','Galmuri11-Bold',12,1,1,2,False,0)
    if n==41:
        P=np.frombuffer(bytes(f[3208+72:3208+72+512]),'>u2').astype(int); c=np.stack([P>>11&31,P>>6&31,P>>1&31],1).sum(1); c0=np.where(P&1,c,99); c0[0]=99; c1=np.where(P&1,c,-1); c1[0]=-1
        grow(f,0,'실황 파워풀 프로야구','Galmuri7',8,1,int(c1.argmax()),int(c0.argmin()),True,0)
    return bytes(f)
FILES=(41,337)
