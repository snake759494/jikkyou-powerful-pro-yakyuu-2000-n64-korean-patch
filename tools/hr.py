"""홈런 입체 글자(파일 201)를 한글 모형으로 바꾸기. 획마다 각기둥(앞뒤·옆면). 원본 정점·명령 자리 안에 넣음"""
import struct,math
MODEL={0x8f30:(0x3bf0,0x5d80,0x9488),0x9490:(0x800,0x2110,0x98c8),0x98d0:(0x2110,0x3bf0,0x9da0),0x9da8:(0x5d80,0x8f30,0xa5a0)}
Z0,Z1=0,72
def R(x0,y0,x1,y1): return ([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],15)
def ring(cx,cy,rx,ry,ix,iy,n=8):
    P=[(math.cos(math.pi*(2*i+1)/n),math.sin(math.pi*(2*i+1)/n)) for i in range(n)]; o=[]
    k=1/math.cos(math.pi/n)
    for i in range(n):
        a,b=P[i],P[(i+1)%n]; o.append(([(cx+a[0]*rx*k,cy+a[1]*ry*k),(cx+b[0]*rx*k,cy+b[1]*ry*k),(cx+b[0]*ix*k,cy+b[1]*iy*k),(cx+a[0]*ix*k,cy+a[1]*iy*k)],5))
    return o
G={'홈':[R(168,0,272,30),R(70,40,370,72),*ring(220,122,112,42,56,15),(R(192,160,248,192)[0],10),R(10,190,430,223),R(70,240,370,269),R(70,308,370,337),R(70,269,128,308),R(312,269,370,308)],
 '런':[R(20,0,255,34),R(195,34,255,64),R(20,64,255,97),R(20,97,80,127),R(20,127,268,161),R(275,66,345,104),R(345,0,408,215),R(66,190,130,300),R(66,299,424,337)],
 '점':[R(20,0,262,46),([(110,46),(178,46),(82,200),(10,172)],15),([(134,112),(190,82),(278,168),(226,204)],15),R(272,82,345,128),R(345,0,410,208),R(90,226,410,266),R(90,326,410,366),(R(90,266,154,326)[0],10),(R(346,266,410,326)[0],10)],
 '만':[R(20,8,262,52),R(20,156,262,200),R(20,52,80,156),R(202,52,262,156),R(306,0,370,238),R(370,88,434,136),R(70,238,134,322),R(70,321,424,366)],
 '루':[R(60,0,380,38),R(318,38,380,74),R(60,74,380,112),R(60,112,122,148),R(60,148,384,187),R(10,214,430,258),R(188,258,252,366)]}
def prism(q,sides,ox,top,sx=1):
    """꼭짓점(아래로 자라는 y) -> [(정점 목록, 삼각형)]"""
    P=[((ox+x)*sx,top-y) for x,y in q]
    if sum(P[i][0]*P[(i+1)%4][1]-P[(i+1)%4][0]*P[i][1] for i in range(4))<0: P=P[::-1]; sides=sum(((sides>>i)&1)<<((2-i)%4) for i in range(4))
    xs=[p[0] for p in P]; ys=[p[1] for p in P]; X0,X1,Y0,Y1=min(xs),max(xs),min(ys),max(ys)
    uv=lambda p:(int((p[0]-X0)/(X1-X0)*2028)+10,int((p[1]-Y0)/(Y1-Y0)*2028)+10)
    V=[];T=[]
    def quad(c,n):
        b=len(V)
        for (p,z) in c: V.append((round(p[0]),round(p[1]),z,*uv(p),*n))
        T.extend([(b,b+1,b+2),(b,b+2,b+3)])
    def nm(p):   # 질감이 법선으로 정해지므로 자리마다 기울여 금빛 변화를 줌
        a=math.sin(p[0]/150+(top-p[1])/110)*36; b=(p[1]-top+180)/180*26; return round(a),round(b),round(math.sqrt(max(1,126**2-a*a-b*b)))
    quad([(p,Z1) for p in P],(0,0,127)); V[:]=[v[:5]+nm(v) for v in V]; quad([(p,Z0) for p in P[::-1]],(0,0,-127))
    for i in range(4):
        if not sides>>i&1: continue
        a,b=P[i],P[(i+1)%4]; dx,dy=b[0]-a[0],b[1]-a[1]; l=math.hypot(dx,dy); quad([(a,Z0),(b,Z0),(b,Z1),(a,Z1)],(round(dy/l*127),round(-dx/l*127),0))
    return V,T
def patch(f):
    W=lambda o:struct.unpack_from('>I',f,o)[0]; new={}
    def digit(o,dx):
        v=[None]*64; B=[]; end=MODEL[o][2]
        while o<end:
            h,l=W(o),W(o+4); c=h>>24
            if c==1:
                n=h>>12&255; e=(h&255)//2
                for i in range(n): v[e-n+i]=struct.unpack_from('>3hH2h3b',f,(l&0xffffff)+16*i)
            for w in ((h,l) if c==6 else (h,) if c==5 else ()): B.append([v[(w>>s&255)//2] for s in(16,8,0)])
            o+=8
        V=[];T=[];O=[]
        for t in B:
            if max(p[0] for p in t)>-190: continue
            q=[(p[0]+dx,p[1],p[2],p[4],p[5],*p[6:9]) for p in t]
            if len(set(V)|set(q))>32: O.append((V,T)); V=[];T=[]
            for p in q:
                if p not in V: V.append(p)
            T.append(tuple(V.index(p) for p in q))
        return O+[(V,T)]
    def text(L,top,sx=1): return [prism(q,s,ox,top,sx) for ch,ox in L for q,s in G[ch]]
    new[0x8f30]=text([('홈',-470),('런',30)],-53,1.35)
    new[0x9490]=digit(0x9490,104)+text([('점',-40)],398)
    new[0x98d0]=digit(0x98d0,112)+text([('점',-40)],398)
    new[0x9da8]=text([('만',-470),('루',10)],400,1.12)
    for o,P in new.items():
        v0,v1,end=MODEL[o]; a=o
        while f[a]!=1: a+=8          # 앞쪽 설정 명령은 그대로
        head=bytes(f[o:a]); D=bytearray(); VB=bytearray(); i=0
        while i<len(P):
            V=[];T=[]
            while i<len(P) and len(V)+len(P[i][0])<=32: T+=[tuple(x+len(V) for x in t) for t in P[i][1]]; V+=P[i][0]; i+=1
            D+=struct.pack('>II',0x01000000|len(V)<<12|len(V)*2,0x3000000|v0+len(VB))
            for p in V: VB+=struct.pack('>3hH2h3bB',*p[:3],0,*p[3:5],*p[5:8],255)
            w=[t[0]*2<<16|t[1]*2<<8|t[2]*2 for t in T]
            for k in range(0,len(w)-1,2): D+=struct.pack('>II',0x06000000|w[k],w[k+1])
            if len(w)&1: D+=struct.pack('>II',0x05000000|w[-1],0)
        D+=struct.pack('>II',0xdf000000,0)
        assert len(VB)<=v1-v0 and o+len(head)+len(D)<=end+8,(hex(o),len(VB)//16,(v1-v0)//16,hex(o+len(head)+len(D)),hex(end))
        f[v0:v0+len(VB)]=VB; f[o:o+len(head)+len(D)]=head+D
