"""한글 롬 빌드: python tools/build.py [out.z64]
원본의 파일표(760개)를 순서대로 다시 쌓는다. 무압축은 그대로, 압축은 klz 로 다시 압축(해시 캐시 out/kc)."""
import os,sys
if os.environ.get('PYTHONHASHSEED')!='0':   # 빌드 결과가 늘 같게
    import subprocess; sys.exit(subprocess.call([sys.executable]+sys.argv,env=dict(os.environ,PYTHONHASHSEED='0')))
import struct,json,hashlib,re,collections,glob
sys.path.insert(0,'tools')
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from ko import *
import lib_asm,klz
from lib import FS,hw,u,HD
from script import ST; import script
from pen import PT
from mksrc import t12
import names,scrref,kbd
ORIG=open('data/orig.z64','rb').read(); FT=0x31a94; N=760; ROMSIZE=0x2000000
FO=0x1c0; FG=0x700      # 글꼴(파일29) 시작, 반각 시작 글자
F11=ImageFont.truetype('fonts/Galmuri11.ttf',12); F9=ImageFont.truetype('fonts/Galmuri9.ttf',10); FC=ImageFont.truetype('fonts/Galmuri11-Condensed.ttf',12); F7=ImageFont.truetype('fonts/Galmuri7.ttf',8)
# 오늘의 히어로 문구 24조각(파일 6 표 0x6e848: 주소, 글자 수<<24). 뒤 빈칸은 글자 수로만
HERO=['연장','회초 ','회말 ','선제','결승','역전','끝내기','타','홈런','번트','희생플','오늘 ','타점 대활약','사이클링 히트 달성','퍼펙트게임 달성','노히트노런 달성','안타 ','완봉승','완투승','무사사구 ','무','실점 호투','점 차를 지킨 호구원','승리투수']
W=lambda *a:b''.join(struct.pack('>H',x&0xffff) for x in a)
def text_mask(s,f,adv,w,h=16,x0=1,y0=2):
    im=Image.new('1',(w,h)); d=ImageDraw.Draw(im); d.fontmode='1'
    for i,c in enumerate(s): d.text((x0+round(i*adv),y0),c,font=f,fill=1)
    return np.array(im)
def outline(m):
    p=np.pad(m,1); o=np.zeros_like(p)
    for dy in(-1,0,1):
        for dx in(-1,0,1): o|=np.roll(np.roll(p,dy,0),dx,1)
    o=o[1:-1,1:-1]; return np.where(m,1,np.where(o,2,0)).astype(np.uint8)
def pack4(g): f=g.reshape(-1); return bytes((f[0::2]<<4|f[1::2]).astype(np.uint8))
def center(m):
    xs=np.where(m.any(0))[0]
    if len(xs)==0: return m
    return np.roll(m,(m.shape[1]-(xs[-1]-xs[0]+1))//2-xs[0],1)
def glyph(c): return pack4(outline(text_mask(c,F11,12,16,x0=2,y0=2)))
def half(c): return outline(center(text_mask(c,F11,8,8,x0=1,y0=2)))
def tiles(s):
    n=len(s)
    if n==4: m=text_mask(s,F11,11.8,48,x0=1,y0=2)
    elif n==5: m=text_mask(s,F9,9.4,48,x0=1,y0=3)
    else: m=text_mask(s,F7,7.9,48,x0=1,y0=4)
    g=outline(m); return [pack4(g[:,i*16:i*16+16]) for i in range(3)]
def fin(ch):
    k=(ord(ch)-0xac00)%28; return 0 if k==0 else 1 if k==8 else 2
def crc6102(r):
    M=0xffffffff; s=0xF8CA4DDC; t1=t2=t3=t4=t5=t6=s
    for (d,) in struct.iter_unpack('>I',bytes(r[0x1000:0x101000])):
        n=(t6+d)&M
        if n<t6: t4+=1
        t6=n; t3^=d; k=d&31; x=((d<<k)|(d>>(32-k)))&M if k else d
        t5=(t5+x)&M
        t2^= x if t2>d else t6^d
        t1+=t5^d
    return (t6^(t4&M)^t3)&M,(t5^t2^(t1&M))&M
def comp(b,old):
    """압축(캐시). 원본 스트림의 면수를 따름"""
    pl=(old[0]>>4)+1; k=hashlib.md5(bytes(b)+bytes([pl])).hexdigest(); p='out/kc/'+k
    if os.path.exists(p): return open(p,'rb').read()
    r=klz.enc(bytes(b),pl); assert bytes(klz.dec(r))[:len(b)]==bytes(b),'압축 확인'
    os.makedirs('out/kc',exist_ok=True); open(p,'wb').write(r); return r
class Rom:
    def __init__(s):
        s.boot=bytearray(ORIG[:struct.unpack_from('>I',ORIG,FT)[0]]); s.new={}
        s.ent=[struct.unpack_from('>II',ORIG,FT+8*i) for i in range(N+1)]
    def raw(s,n): return ORIG[s.ent[n][0]:s.ent[n+1][0]] if n<N-1 else ORIG[s.ent[n][0]:END]
    def f(s,n):
        """고칠 파일(bytearray)"""
        if n not in s.new: s.new[n]=bytearray(FS[n])
        return s.new[n]
    def link(s,extra):
        """extra: 맨 뒤에 붙일 자료 -> (롬, 그 자리)"""
        out=bytearray(s.boot); big=[]
        J=[(bytes(s.new[n]),s.raw(n)) for n in s.new if s.new[n]!=FS[n] and s.ent[n][1]>>31]   # 새로 압축할 것은 네 갈래로 미리
        J=[j for j in J if not os.path.exists('out/kc/'+hashlib.md5(j[0]+bytes([(j[1][0]>>4)+1])).hexdigest())]
        if len(J)>2:
            from concurrent.futures import ProcessPoolExecutor as PE
            with PE(4) as p: list(p.map(comp,*zip(*sorted(J,key=lambda j:-len(j[0])))))
        for n in range(N):
            z=s.ent[n][1]; struct.pack_into('>I',out,FT+8*n,len(out))
            b=s.raw(n)
            if n in s.new and s.new[n]!=FS[n]:
                d=bytes(s.new[n]); b=comp(d,b) if z>>31 else d
                struct.pack_into('>I',out,FT+8*n+4,z&0x80000000|len(d))
                if len(d)!=len(FS[n]): big.append((n,len(FS[n]),len(d)))
            out+=b; out+=bytes(-len(out)%16)
        struct.pack_into('>I',out,FT+8*N,len(out)); print('파일 끝 %x -> %x'%(END,len(out)),'크기 바뀐 파일',big)
        at=len(out); out+=extra; out+=b'\xff'*(ROMSIZE-len(out)); return out,at
END=0xf63524+15&~15
def enc(t,M,tight=True):
    L=[]; i=0; PR={'. ':0x908,', ':0x909,'! ':0x90a,'? ':0x90b}
    while i<len(t):
        m=TAG.match(t,i)
        if m: L.append(0x901+TAGS.index(m[1])); i=m.end(); continue
        if tight and t[i:i+2] in PR and i+2<len(t): L.append(PR[t[i:i+2]]); i+=2; continue
        c=t[i]; i+=1
        if c=='/': L.append('/')
        elif c=='_': L.append(0)
        elif c==' ': L.append(SP)
        elif c in M: L.append(M[c])
        elif c in H: L.append(H[c])
        elif c in FULL: L.append(FULL[c])
        else: raise Exception('글자 없음 %r in %r'%(c,t))
    return L
lw=lambda t:sum(2 if isk(c) or c=='_' or c in FULL else 1 for c in TAG.sub('가',t))
def wrap(t,n):
    L=['']
    for w in t.split(' '):
        if L[-1] and lw(L[-1])+1+lw(w)>n: L.append(w)
        else: L[-1]+=(' ' if L[-1] else '')+w
    return '/'.join(L)
def fill(t,w,h):
    """줄바꿈 부호가 없는 고정 폭 창: 줄마다 빈칸을 채워 폭을 맞춘다(마지막 줄까지 채워야 앞 글이 지워짐)"""
    L=[y for x in t.split('/') for y in wrap(x,w).split('/')]; assert len(L)<=h and all(lw(x)<=w for x in L),(t,L); L+=['']*(h-len(L)); o=''
    for k,x in enumerate(L): n=w-lw(x)-(2 if k==h-1 and h==3 else 0); o+=x+' '*(n%2)+'_'*(n//2)
    return o
# ---------------------------------------------------------------- 대본
GAPS=json.load(open('meta/gaps.json')) if os.path.exists('meta/gaps.json') else []
LEAD=set(json.load(open('meta/lead.json'))) if os.path.exists('meta/lead.json') else set()
GAPN=set(json.load(open('meta/gapn.json')))   # 이름·낱말 호출 앞에 한 칸
CTX=json.load(open('meta/ctx.json',encoding='utf8')) if os.path.exists('meta/ctx.json') else {}   # {"앞번호,번호":"번역"}
def assemble(S,ids,T,M,A,NAME):
    """대본 다시 쓰기 -> (라벨표 앞까지의 바이트, {옛 주소:새 주소})"""
    P=S.parse(); assert not S.err; F=S.F; PX={p[0]:i for i,p in enumerate(P)}; key=lambda i:ids[t12(P[i][3])]
    def first(j,n=30):
        for _ in range(n):
            if P[j][1]==0xa: j=PX[S.LAB[P[j][3][0]]]
            elif P[j][1] in(9,0xe,0xf): j+=1
            else: break
        return j
    def gap(i,a):
        """줄바꿈 없이 이어지는 조각 사이 띄어쓰기"""
        j=i+1
        while j<len(P) and P[j][1] in(3,9,5): j+=1
        if j==len(P) or not a or a=='.' or a[-1] in ' /_': return ''
        if P[j][1]==0xb or P[j][1] in NAME:
            if a[-1] not in ',.!?' and key(i) not in GAPN: return ''
            k=first(PX[S.LAB[P[j][3][0]]]) if P[j][1]==0xb else j
            return ' ' if P[k][1] in NAME or P[k][1]==0 and P[k][3] and isk(T[key(k)][:1] or ' ') else ''
        if a[-1] in ',.!?':   # 소리·표정 명령만 끼고 이어지는 외침: '깡~! 깡~!'
            while j<len(P)-1 and P[j][1] in(2,3,4,5,9,0x1e,0x1f,0x3a,0x3c,0x3e,0x40,0x42,0x44,0x4b,0x52): j+=1
        if P[j][1] or not P[j][3]: return ''
        b=T[key(j)]
        if not b or b[0] in ' /_': return ''
        if [key(i),key(j)] in GAPS: return ' '
        return ' ' if a[-1] in ',.!?)' and (isk(b[0]) or b[0].isalnum() or b[0]=='(') else ''
    def lead(i):
        """호출(이름·낱말) 바로 뒤에 붙는 문장 가운데 조사가 아닌 것: 앞에 한 칸"""
        if key(i) not in LEAD: return ''
        j=i-1
        while j>=0 and P[j][1] in(9,3): j-=1
        return ' ' if P[j][1]==0xb or P[j][1] in NAME else ''
    nb=bytearray(); pos={}; prev=None
    for i,p in enumerate(P):
        if i and P[i-1][1] in(8,0xa):
            while len(nb)&3: nb+=b'\0'
        pos[p[0]]=len(nb)
        if NAME[0]==0x2b:   # 원본 버그 고침: 안타 이름 호출(라벨 204)이 '!'와 줄바꿈까지 찍어 '안타!/!'가 되던 것
            z=PX[S.LAB[204]]; z=next(j for j in range(z,z+12) if P[j][1]==0 and T[key(j)]=='!') if 'z204' not in pos else pos['z204']; pos['z204']=z
            if i in(z,z+1): continue
            if p[1]==6 and P[i-1][1]==0xb and P[i-1][3]==[204]: nb+=F[P[z][0]:P[z][0]+2]+bytes.fromhex('%03x'%enc('!',M)[0]+'fff'+'0'*2)
        if p[1]==0 and p[3]:
            k=key(i); t=CTX.get('%s,%d'%(prev,k),T[k]); prev=k; t=t+' ' if NAME[0]==0x2b and p[0] in(0x34cc,0x35fa,0x4c10,0x4c72) else t   # 페넌트: '9회말. 1루에'
            c=[0x800 if x=='/' else x for x in enc(lead(i)+t+gap(i,t),M)]+[0xfff]
            h=''.join('%03x'%x for x in c); h+='0'*(-len(h)%4); nb+=F[p[0]:p[0]+2]+bytes.fromhex(h)
        elif p[1]==0: nb+=F[p[0]:p[0]+4]
        else: nb+=F[p[0]:p[0]+2+2*len(p[3])]
    while len(nb)&3: nb+=b'\0'
    pos[S.TB]=len(nb); return nb,pos
def imgc(n):
    k=hashlib.md5(open('tools/img.py','rb').read())
    for p in('tr/img/%03d.txt'%n,'tr/img/auto/%03d.txt'%n): k.update(open(p,'rb').read() if os.path.exists(p) else b'-')
    return 'out/imgc/%03d_%s'%(n,k.hexdigest())
def mkimg(n):
    import img; d=bytes(img.apply(n)[0]); os.makedirs('out/imgc',exist_ok=True)
    for z in glob.glob('out/imgc/%03d_*'%n): os.remove(z)
    open(imgc(n),'wb').write(d)
def refs(n,S,full):
    """오버레이 n 이 대본을 직접 가리키는 곳: 낱말 표(full 구간)와 코드의 lui/addiu"""
    P=S.parse(); st={P[0][0]}|{b[0] for a,b in zip(P,P[1:]) if a[1] in(8,0xa)}; at={p[0] for p in P}
    b=bytes(FS[n]); base=struct.unpack_from('>I',b,8)[0]; ws=[(o,struct.unpack_from('>I',b,o)[0]&0xffffff) for a,e in full for o in range(a,e+1,4)]
    assert all(v in st for o,v in ws)
    WW=lambda o:struct.unpack_from('>I',b,o)[0]; pr=[]
    for o,a,r,h in scrref.scan(n,at,S.TB,len(S.F))[2]:
        for q,v in h:
            if v not in st: continue
            rr=WW(q)>>16&31      # 대본 포인터는 sw rr,0(구조체) 로 들어감
            ok=False
            for k in range(q+4,q+0x20,4):
                w=WW(k)
                if w>>26==0x2b and w>>16&31==rr: ok=w&0xffff==0; break
            if ok: pr.append((o,q,v))
    return ws,pr
def main(out='out/ko.z64'):
    if struct.pack('>II',*crc6102(ORIG))!=ORIG[0x10:0x18]: raise Exception('crc')
    R=Rom(); M,four,slots,npri,A=build_map(); A|=set('묘뷰캄랭샤슈쇼')
    # --- 글꼴
    f1=R.f(29); G=lambda k:slice(FO+(k-1)*128,FO+k*128)
    tl={}; NM={}; tfin={}; tab=names.tables(); usedn={NAMES[names.key(bytes(FS[n]),o)] for n,L in tab.items() for o in L}
    # 칸 1~0x60은 석세스·이름 고치기 화면이 얼굴 그림 자리로 덮어쓴다: 원본에서도 그 칸을 쓰던 이름표(프로 선수표 231 등)에만 준다. 표 6·25(석세스 동료)는 안 됨
    KY={}
    for n,L in tab.items():
        for o in L: k=names.key(bytes(FS[n]),o); KY.setdefault(NAMES[k],[]).append(n not in(6,25))
    avail=list(range(0x61,0x7f))+slots[::-1]; low=list(range(1,0x61))
    for v in sorted(usedn,key=lambda v:(all(KY[v]),v)):
        if len(v)<=3: continue
        if all(KY[v]) and low: avail=low+avail; low=[]
        cs=[]
        for k,t in enumerate(tiles(v)):
            ky=(t,k==2 and fin(v[-1]))
            if ky not in tl:
                tl[ky]=avail.pop(0); f1[G(tl[ky])]=t
                if k==2: tfin[tl[ky]]=fin(v[-1])
            cs.append(tl[ky])
        NM[v]=cs
    used=set(tl.values()); slots=[c for c in range(0x181,0x701) if c not in KEEP and c not in used]
    # 이름 입력판: 이어진 40칸은 낱자, 나머지는 가나다순 음절(조합 중간에 거치는 음절까지)
    J0=next(c for c in slots if all(c+i in set(slots) for i in range(40))); JS=list(range(J0,J0+40)); slots=[c for c in slots if c not in JS]
    pri=[c for c,k in sorted(M.items(),key=lambda x:x[1]) if 0x81<=k<=0x120]; ps=set(pri); assert len(pri)==160
    base=lambda c:chr(ord(c)-(ord(c)-0xac00)%28)
    def need(c):
        j=kbd.JONG[(ord(c)-0xac00)%28]; r=[base(c),c]
        if j in kbd.SPL: r.insert(1,chr(ord(base(c))+kbd.JONG.index(kbd.SPL[j][0])))
        return r
    want=dict.fromkeys(c for c in sorted(A) if c not in ps)
    for c in list(want)+pri:
        for x in need(c):
            if x not in ps: want.setdefault(x)
    FILL=''.join(chr(x) for x in range(0xac00,0xd7a4) if (x-0xac00)%28 in(0,1,4,8,16,17,21) and ((x-0xac00)//28)%21 in(0,1,4,5,6,8,13,18,20) and (x-0xac00)//588 not in(1,4,8,10,13))
    for c in list(dict.fromkeys(EXTRA))+list(FILL):
        if isk(c):
            n=[x for x in dict.fromkeys(need(c)) if x not in ps and x not in want]
            if len(want)+len(n)<=len(slots): want.update(dict.fromkeys(n))
    miss=''.join(c for c in dict.fromkeys(EXTRA) if isk(c) and c not in want and c not in ps); print('음절',len(want)+160,'이름용 빠짐',len(miss),miss); assert len(want)<=len(slots); rest=sorted(want)
    for c in rest: M.pop(c,None)
    skips=set(range(slots[0],0x701))-set(slots); M.update(zip(rest,slots)); slots=slots[len(rest):]
    for c,k in zip(kbd.JAMO,JS): f1[G(k)]=glyph(c)
    json.dump({'M':M,'NM':NM,'H':H,'FULL':FULL,'slots':slots},open('out/map.json','w',encoding='utf8'),ensure_ascii=False)
    for c,k in M.items(): f1[G(k)]=glyph(c)
    def puthalf(k,g):
        i=k-0x801; o=FO+(FG+i//2)*128; a=np.frombuffer(bytes(f1[o:o+128]),np.uint8); a=np.stack([a>>4,a&15],1).reshape(16,16).copy()
        a[:,(i&1)*8:(i&1)*8+8]=g; f1[o:o+128]=pack4(a)
    for c in FREE_H:
        if c!='_': puthalf(H[c],half(c))
    # --- 상주 라이브러리
    RM={v:k for k,v in M.items()}; RH={v:k for k,v in H.items()}; FH={'0':2,'1':1,'3':2,'6':2,'7':1,'8':1,'L':1,'R':1,'M':2,'N':2,'l':1,'r':1,'m':2,'n':2}
    final=lambda c:fin(RM[c]) if c in RM else tfin[c] if c in tfin else FH.get(RH.get(c,''),0)
    lib,ent,V=lib_asm.build(M,H,final); lib=bytearray(lib); BASE,LIM=lib_asm.BASE,lib_asm.LIM; assert len(lib)<=LIM-BASE
    pool=[BASE+len(lib)+3&~3]; print('라이브러리 %x / %x'%(len(lib),LIM-BASE)); lib+=bytes(LIM-BASE-len(lib))
    ov=lambda n,va:va-struct.unpack_from('>I',FS[n],8)[0]
    def pat(n,va,b): o=ov(n,va); R.f(n)[o:o+len(b)]=b
    J=lambda a:struct.pack('>II',0x08000000|(a&0xfffffff)>>2,0); J1=lambda a:struct.pack('>I',0x08000000|(a&0xfffffff)>>2)
    pat(10,0x8023dfe4,J1(0x8023e0b8)); pat(10,0x8023e184,J(ent['D']))
    pat(13,0x802122a8,J(0x802123c8)); pat(13,0x80212468,J(ent['E']))
    pat(6,0x8013b99c,J(ent['walk']))
    # 경기 때 늘 싣는 56자
    CS=cstr(); cnt=collections.Counter(c for k,(n,t,i) in CS.items() if k[0] in(16,6) for c in t if M.get(c,0)>=0x181)
    need=sorted({M[c] for t in HERO+[t for (f,a),(n,t,i) in CS.items() if f==16] for c in t if M.get(c,0)>=0x181}); print('경기 글자',len(need)); assert len(need)<=56
    L=need+[M[c] for c,_ in cnt.most_common(90) if M[c] not in need][:56-len(need)]; assert len(L)==56; R.f(6)[0x6805c:0x6805c+112]=W(*L)
    LU={}
    # --- 이름 입력판(파일 4). 6편과 달리 두 군데(석세스 10, 이름 고치기 7)
    zb,ze,ZT=kbd.build(FS[4],M,J0,pri,rest,skips,H,set(M.values())|set(JS)|used); R.f(4)[:]=zb
    import xr
    for n in(7,10):
        a0=struct.unpack_from('>I',FS[n],8)[0]; b=R.f(n)
        for kind,va,v in xr.scan(n,0x800de9c0,0x800e05b0):
            t={0x800dfef8:0,0x800dff34:1,0x800dff70:2,0x800dffc0:3,0x800e04e4:4}.get(v)
            if kind!='addiu' or t is None: continue
            rs=struct.unpack_from('>I',FS[n],va-a0)[0]>>21&31; q=va-a0-4
            while True:
                x=struct.unpack_from('>I',FS[n],q)[0]
                if x>>26==15 and x>>16&31==rs: break
                q-=4; assert va-a0-q<0x80
            LU.setdefault((n,q),set()).add(ZT[t]); struct.pack_into('>H',b,va-a0+2,ZT[t]&0xffff); struct.pack_into('>H',b,q+2,lib_asm.hi(ZT[t]))
    assert all(len({lib_asm.hi(v) for v in x})==1 for x in LU.values()),LU
    J3=lambda a:struct.pack('>I',0x0c000000|(a&0xfffffff)>>2)
    for n,k,key,dl,pg in((10,'D',0x80222da8,(0x80222c20,0x80222f74),(0x8022284c,0x80222ffc)),(7,'A',0x80219640,(0x802194c8,0x802198ac),(0x8021940c,))):
        pat(n,key,J(ze[k+'_key']))
        for d in dl: pat(n,d,J3(ze[k+'_del']))
        for d in pg: pat(n,d,J3(ze[k+'_pg']))
    # 한글판(0번)의 가로 끝은 늘 10칸: 쪽 번호를 보지 않게
    for n,va,ten,outp in((10,0x80221df0,0x80221e28,0x80221f50),(7,0x8021784c,0x80217884,0x802179ac)):
        assert struct.unpack_from('>I',FS[n],ov(n,va))[0]>>16==0x1083
        pat(n,va,struct.pack('>3I',0x10800000|(ten-va-4>>2),0,0x14830000|(outp-va-12>>2)&0xffff))
    # --- 암호 글자(반각 가나 64자): 소리대로 적은 반각 한글로. 0x801+k -> 0x830+k
    half8=lambda c:outline(center(text_mask(c,FC,8,8,x0=0,y0=2)))
    KA='아이우에오카키쿠케코사시스세소타치츠테토나니누네노하히후헤호마미무메모야유요라리루레로와을응'
    PW={0x801+i:c for i,c in enumerate(KA)}; PW.update({0x838+i:c for i,c in enumerate('가기구게고자지즈제조다디두데도바비부베보')})
    for k,c in PW.items(): puthalf(k+0x30,half8(c))
    b=R.f(6)
    for a in range(0x6d068,0x6d2b4,2):
        c=hw(a,bytes(FS[6]))
        if c in PW: b[a:a+2]=W(c+0x30)
    for n,o in((7,0x53a8),(22,0xc88)):   # 탁음(빨강) 판정 기준
        assert hw(o+2,bytes(FS[n]))==0x838; R.f(n)[o+2:o+4]=W(0x868)
    # --- 페넌트 약칭 입력판(반각 4글자, 코드=0x800|바이트): 5칸x5묶음x9줄
    PX='파피푸페포거너더러머버서어저허그느드르므브트프흐으한김박최정강신윤장임송양'; hk={c:k+0x30 for k,c in PW.items()}
    for i,c in enumerate(PX): hk[c]=0x87c+i; puthalf(0x87c+i,half8(c))
    assert 0x87c+len(PX)-1<=0x8a0 and not set(hk.values())&set(H.values())
    hk.update({c:k for c,k in H.items() if k<0x830}); hk.update({chr(65+i):0x8a1+i for i in range(26)}); hk.update({chr(48+i):0x8bb+i for i in range(10)})
    BD=['아이우에오카키쿠케코사시스세소타치츠테토나니누네노','하히후헤호마미무메모야유요와을라리루레로응으한김박','가기구게고자지즈제조다디두데도바비부베보파피푸페포',
        '거너더러머버서어저허그느드르므브트프흐 최정강신윤','장임송양                     ','abcdefghijklmnopqrstuvwxy','z                        ','ABCDEFGHIJKLMNOPQRSTUVWXY','Z    0123456789']
    # 리그 참가자 이름칸 글꼴(파일 152, 8x8: 1=글자 2=바탕, 16x16 칸의 위 절반에 두 글자)
    f=R.f(152)
    for c in sorted({c for c in ''.join(BD) if isk(c) or c.islower()}):
        i=hk[c]-0x801; o=(i//2)*128; g=text_mask(c,F7,8,8,h=12,x0=0,y0=0); u=max(0,np.where(g.any(1))[0][-1]-7); assert not g[:u].any(),c; g=g[u:u+8]
        a=np.frombuffer(bytes(f[o:o+64]),np.uint8); a=np.stack([a>>4,a&15],1).reshape(8,16).copy(); a[:,(i&1)*8:(i&1)*8+8]=np.where(g,1,2); f[o:o+64]=pack4(a)
    b=R.f(14); B14=bytes(FS[14]); T8=0x4af68-0x110; assert B14[T8-4:T8+5]==bytes([0xfe,0,0,0,1,2,3,4,5])
    for r,l in enumerate(BD):
        l=l.ljust(25)[:25]; c=[hk[x] if x!=' ' else 0x800 for x in l]
        for i,k in enumerate(c):
            if r*25+i<0xdc and not(r==8 and i>=15): b[T8+r*25+i]=k&0xff if k!=0x800 else 0
        g=[]
        for q in range(5): g+=c[q*5:q*5+5]+[0x800]
        o=0x4af68+r*60
        if r==8: g[18:]=[hw(o+2*i,B14) for i in range(18,29)]
        b[o:o+58]=W(*g[:29])
    # --- 팩 안내창·저장 메시지(반각 글꼴: 파일 141의 0xac00, 파일 153)
    import mkpk
    PKS=mkpk.load(); pk={c:0x8de+i for i,c in enumerate(sorted({c for f,o,n,t in PKS for c in t if isk(c)}))}; assert max(pk.values())<0x980
    pk.update({chr(65+i):0x8a1+i for i in range(26)}); pk.update({chr(48+i):0x8bb+i for i in range(10)}); pk.update({' ':0x800,'!':0x8cc,'?':0x8ce,'.':0x8d1,',':0x8d3,'-':0x8d7,'/':0x8d8})
    for n,o0 in((141,0xac00),(153,0)):
        f=R.f(n)
        for c,k in pk.items():
            if not isk(c): continue
            i=k-0x801; o=o0+(i//2)*128; a=np.frombuffer(bytes(f[o:o+128]),np.uint8); a=np.stack([a>>4,a&15],1).reshape(16,16).copy()
            a[:,(i&1)*8:(i&1)*8+8]=text_mask(c,FC,8,8,x0=0,y0=2)*2; f[o:o+128]=pack4(a)
    for f,o,n,t in PKS:
        c=[pk[x] for x in t.rstrip()]; L0=next(i for i in range(n) if hw(o+2*i,bytes(FS[f]))==0xffff); c+=[0x800]*(L0-len(c))   # 창 크기가 원본과 같게
        if len(c)+1>n: print('안내창 넘침',f,'%x'%o,len(c)+1,n,t); c=c[:n-1]
        R.f(f)[o:o+2*n]=W(*c,*[0xffff]*(n-len(c)))
    import voice; voice.apply(bytes(FS[11]),R.f(11),M,0x149)
    # --- 대본
    sid=HD('meta/ids_story.json'); st=story()
    nb,pos=assemble(ST,sid,st,M,A,(0x30,0x2c)); print('석세스 대본 %x / %x'%(len(nb),ST.TB)); assert len(nb)<=ST.TB
    nf=R.f(51); nf[:ST.TB]=bytes(ST.TB); nf[:len(nb)]=nb
    for i,l in enumerate(ST.LAB): struct.pack_into('>I',nf,ST.TB+4*i,0x03000000|pos[l])
    def fix(n,ws,pr,pos):
        b=R.f(n)
        for o,v in ws: struct.pack_into('>I',b,o,0x03000000|pos[v])
        for o,q,v in pr:
            x=0x03000000|pos[v]; struct.pack_into('>H',b,o+2,(x+0x8000)>>16); struct.pack_into('>H',b,q+2,x&0xffff)
        print('직접 주소',n,len(ws),len(pr))
    fix(10,*refs(10,ST,[(0x38a68,0x38a78),(0x39c38,0x39f04),(0x3c5ac,0x3c9c8)]),pos)
    pid=HD('meta/ids_story.json'); pid.update(HD('meta/ids_pen.json')); pt=pen()
    nb,pos=assemble(PT,pid,pt,M,A,(0x2b,0x2c)); print('페넌트 대본 %x / %x'%(len(nb),PT.TB)); assert len(nb)<=PT.TB
    nf=R.f(260); nf[:PT.TB]=bytes(PT.TB); nf[:len(nb)]=nb
    for i,l in enumerate(PT.LAB): struct.pack_into('>I',nf,PT.TB+4*i,0x03000000|pos[l])
    # 원본 버그 고침: 7회 이후 추가점 이야기에서 조건 분기가 자기 자신으로 되돌아가 영원히 멈춤(라벨 151·249)
    q=pos[0x42ec]; assert nf[q:q+8].hex()=='00130035000600f9'; nf[q+6:q+8]=b'\0\xfa'
    q=pos[0x2df4]; assert nf[q:q+8].hex()=='0013003500060097'; nf[q+6:q+8]=b'\0\x95'
    struct.pack_into('>I',nf,PT.TB+4*134,0x03000000|pos[PT.LAB[150]]); struct.pack_into('>I',nf,PT.TB+4*149,0x03000000|pos[0x2e1c])
    fix(13,*refs(13,PT,[]),pos)
    # --- 고정 문자열
    free={}; big=[]; WR=json.load(open('tr/wrap.json')) if os.path.exists('tr/wrap.json') else {}
    for (f,a),(n,t,i) in sorted(CS.items()):
        if f==4 or f==6 and 0x6e908<=a<0x6ea5c: continue
        w=WR.get(str(i)) or (34 if f==17 and n>60 else 0)
        if w: t='/'.join(wrap(x,w) for x in t.split('/'))
        if f==11 and 0xb070<=a<0xb320:   # 음성 입력 안내문: 16칸×2줄을 빈칸으로 다 채워야 앞 글이 지워짐
            L=[x+' '*((32-lw(x))%2)+'_'*((32-lw(x))//2) for x in t.split('/')]; assert all(lw(x)==32 for x in L) and len(L)<3,(t,[lw(x) for x in L]); t=''.join(L+['_'*16]*(2-len(L)))
        if f==17 and n>60 and (t.count('/')>5 or max(map(lw,t.split('/')))>34): print('시나리오 넘침',i,t)
        if f==15 and (426<=i<=447 or 452<=i<=476): t=fill(t,10,5) if i<450 else fill(t,32,3)
        c=[0x90c if x=='/' else 0x800 if x==SP else x for x in enc(t,M,tight=False)]; b=R.f(f); n+=1
        if len(c)+1<=n:
            b[a:a+2*len(c)+2]=W(*c,0xffff)
            if n-len(c)-1>=8: free.setdefault(f,[]).append((a+2*len(c)+2,a+2*n))
        else: big.append((len(c)+1,f,a,c,n,i))
    hp=0x6e908; hb=R.f(6); hs={}
    for i,t in enumerate(HERO):
        x=W(*[0x800 if c==SP else c for c in enc(t.rstrip(),M,tight=False)],0xffff)
        if x not in hs: hs[x]=hp; hb[hp:hp+len(x)]=x; hp+=len(x); assert hp<=0x6ea5c
        struct.pack_into('>II',hb,0x6e848+8*i,0x8011af00+hs[x],len(t)<<24)
    STR=0x1f80000; blob=bytearray(); prio=lambda f,a:0 if f==6 and a>=0x6ff00 else 1
    lost=0; seen={}; resident={f:struct.unpack_from('>I',FS[f],8)[0] for f in range(6,25)}; np_=pool[0]
    for ln,f,a,c,n,i in sorted(big,key=lambda x:(prio(x[1],x[2]),-x[0])):
        b=R.f(f); k=(f,tuple(c)) if f in resident else (0,tuple(c)); va=seen.get(k) or seen.get((0,tuple(c)))
        if n<3: print('짧음',f,hex(a),i,CS[f,a][1]); lost+=1; continue
        if not va:
            for r in sorted(free.get(f,[]) if f in resident else [],key=lambda r:r[1]-r[0]):
                if r[1]-r[0]>=2*ln:
                    free[f].remove(r); free[f].append((r[0]+2*ln,r[1])); va=resident[f]+r[0]; b[r[0]:r[0]+2*ln]=W(*c,0xffff); break
            else:
                if pool[0]+2*ln<=LIM: va=pool[0]; pool[0]+=2*ln; lib[va-BASE:va-BASE+2*ln]=W(*c,0xffff); k=(0,tuple(c))
                else: va=0xb0000000|STR+len(blob); blob+=W(*c,0xffff); blob+=bytes(-len(blob)%4); k=(0,tuple(c))
            seen[k]=va
        b[a:a+6]=W(0x90d,va>>16,va&0xffff)
    print('옮긴 문자열',len(big),'못 넣음',lost,'라이브러리 남음',LIM-pool[0],'롬 문자열 %x'%len(blob))
    # --- 선수 이름
    def nm(v):
        if len(v)==1: return [0,M[v],0]
        if len(v)==2: return [M[v[0]],0,M[v[1]]]
        if len(v)==3: return [M[c] for c in v]
        return NM[v]
    for n,L in tab.items():
        b=R.f(n)
        for o in L: b[o:o+6]=W(*nm(NAMES[names.key(bytes(FS[n]),o)]))
    # --- 그림
    import img,texko
    q=os.environ.get('NOIMG',''); NOI=set(range(N)) if q=='all' else {int(x) for x in q.split(',') if x}; grow=0
    L=sorted({int(re.search(r'(\d+)\.txt',p)[1]) for p in glob.glob('tr/img/[0-9]*.txt')+glob.glob('tr/img/auto/[0-9]*.txt')}-NOI); need=[n for n in L if not os.path.exists(imgc(n))]
    if need:
        from concurrent.futures import ProcessPoolExecutor as PE
        with PE(4) as p: list(p.map(mkimg,sorted(need,key=lambda n:-len(FS[n]))))
    for n in L:
        d=open(imgc(n),'rb').read()
        grow+=len(d)-len(FS[n]); o=R.new.pop(n,None); b=R.f(n); b[:]=d
        if o is not None:   # 이름표 등으로 이미 고친 파일: 고친 자리를 그림 위에 다시 얹는다
            z=[i for i in range(len(o)) if o[i]!=FS[n][i]]; assert len(o)==len(FS[n]) and all(d[i]==FS[n][i] for i in z),('겹침',n)
            for i in z: b[i]=o[i]
            print('그림 위에 덧씀',n,len(z))
    if q!='all':
        for n in texko.FILES: b=R.f(n); b[:]=texko.patch(n,bytes(b),lambda k:bytes(FS[k]))
        import title
        for n in title.FILES: b=R.f(n); b[:]=title.patch(n,bytes(b))
    print('그림 늘어난 양',grow)
    import ko
    # --- 파일 53(석세스 시합 전후 대사)·55(파일 삭제 안내)의 문자열
    f=R.f(53); g=R.f(10); at=0x512c0; pt={'':0x512bc}
    for o,q in ko.m53():
        for i,t in enumerate(q):
            assert lw(t)<=36,t
            if t not in pt:
                c=enc(t,M,False)+[0xffff]; c+=[0]*(len(c)&1); pt[t]=at; w=b''.join(struct.pack('>H',x) for x in c); f[at:at+len(w)]=w; at+=len(w)
            old=struct.unpack_from('>I',g,o+4*i)[0]; assert old>>12==0x3051 or old>>12==0x3052,(hex(o),hex(old)); struct.pack_into('>I',g,o+4*i,0x3000000|pt[t])
    print('파일 53 문자열 끝',hex(at),'/ 0x527c0'); assert at<=0x527c0
    import hr; hr.patch(R.f(201))   # 홈런 입체 글자
    f=R.f(55); w=b''.join(struct.pack('>H',x) for x in enc(ko.F55,M,False)+[0xffff]); assert len(w)<=32; f[0x39e20:0x39e20+len(w)]=w
    # --- 마무리
    for n in os.environ.get('NOF','').split(','):
        if n: R.new.pop(int(n),None)
    rom0,at=R.link(b''); s,stub=lib_asm.stubs(at,LIM-BASE,ent['strw1'],ent['strw2'])
    for va,b in ({} if 'S' in os.environ.get('NO','') else s).items(): o=va-0x80000400+0x1000; R.boot[o:o+len(b)]=b
    for va,old,k in((0x8000b120,0x3c018003,'obj0'),(0x8000b9a4,0x27de0002,'obj1')):
        o=va-0x80000400+0x1000; assert struct.unpack_from('>I',R.boot,o)[0]==old; R.boot[o:o+8]=struct.pack('>II',0x0c000000|(ent[k]&0xfffffff)>>2,0)
    o=0x8000571c-0x80000400+0x1000; R.boot[o:o+4]=struct.pack('>I',0x0c000000|(stub&0xfffffff)>>2) if 'S' not in os.environ.get('NO','') else R.boot[o:o+4]
    rom,at2=R.link(bytes(lib)); assert at==at2 and at+len(lib)<=STR; rom[STR:STR+len(blob)]=blob
    struct.pack_into('>II',rom,0x10,*crc6102(rom)); open(out,'wb').write(rom); print('완료',out,'빈 글자칸',len(slots))
if __name__=='__main__': main(*sys.argv[1:])
