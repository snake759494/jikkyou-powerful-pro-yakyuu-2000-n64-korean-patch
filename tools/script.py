"""대본 해석. 명령=하위바이트, 매개=상위바이트, 문장=12비트 묶음(0xfff 끝, 0x800 줄바꿈)"""
from lib import *
import collections
NOP=0x5e
ARG={i:0 for i in range(NOP)}
ARG[0xa]=ARG[0xb]=1; ARG[0xd]=2
for i in range(0xe,0x1e): ARG[i]=3
for i in range(0x1e,0x2e): ARG[i]=2
for i in(0x2e,0x2f,0x4b,0x4c): ARG[i]=1
JMP={0xa:0,0xb:0,0xd:1}; JMP.update({i:2 for i in range(0xe,0x1e)})
class S:
    def __init__(s,b,TB=None):
        F=s.F=bytes(b)
        if TB is None:   # 끝에서부터 라벨표 찾기
            TB=len(F)
            while TB>=4 and F[TB-4]==3 and (struct.unpack_from('>I',F,TB-4)[0]&0xffffff)<len(F): TB-=4
        s.TB=TB; s.LAB=[struct.unpack_from('>I',F,o)[0]&0xffffff for o in range(TB,len(F)-3,4)]; s.LS=set(s.LAB)
    def text(s,o):
        L=[];h=0;F=s.F
        while True:
            p=o*2+h; v=0
            for k in range(3): x=F[(p+k)>>1]; v=v<<4|(x>>4 if (p+k)%2==0 else x&15)
            h+=3
            if v==0xfff: break
            L.append(v)
        e=o+(h+1)//2; e+=e&1
        return L,e
    def step(s,o,prev):
        """한 명령 -> (항목 또는 None, 다음 위치). 못 풀면 None"""
        F=s.F
        if o&2 and hw(o,F)==0 and (prev is None or prev in(8,0xa,0xc,5,6,7) or o+2 in s.LS): return None,o+2
        t0=o; op=F[o+1]; par=F[o]; o+=2
        if op>=NOP and par: return 0
        if op==0:
            t,o=s.text(o)
            if any(not(c==0 or c==0x800 or 0x80<=c<=0x700 or 0x801<=c<0x900) for c in t): return 0
            it=(t0,op,par,t)
        else:
            n=0 if t0 in s.stray else ARG.get(op,0); it=(t0,op,par,[hw(o+2*i,F) for i in range(n)]); o+=2*n
            if op in JMP and it[3] and it[3][JMP[op]]>=len(s.LAB): return 0
        if any(x in s.LS for x in range(t0+2,min(o,s.TB),2)): return 0
        return it,o
    def look(s,o,prev,n=12):
        for _ in range(n):
            if o>=s.TB: return True
            r=s.step(o,prev)
            if not r: return False
            if r[0]: prev=r[0][1]
            o=r[1]
        return True
    def parse(s):
        o=0; out=[]; prev=None; s.err=None; s.stray=set()
        while o<s.TB:
            r=s.step(o,prev)
            if not r: s.err=(o,s.F[o+1]); break
            it,q=r
            if it and prev==0x42 and it[2]==0 and it[1]!=0 and out[-1][2]==0 and ARG.get(it[1],0) and not s.look(o,prev): s.stray.add(o); it=(it[0],it[1],it[2],[]); q=o+2
            if it: out.append(it); prev=it[1]
            o=q
        return out
ST=S(FS[51])
if __name__=='__main__':
    for s in(ST,S(FS[260])):
        P=s.parse(); at={p[0] for p in P}; print('TB',hex(s.TB),len(P),'err',s.err,'labels off',sum(l not in at for l in s.LAB),len(s.LAB))
        C=collections.Counter(p[1] for p in P); print({hex(k):v for k,v in sorted(C.items())})
        tx=[p for p in P if p[1]==0]; U={tuple(t[3]) for t in tx}; print('texts',len(tx),'uniq',len(U),'chars',sum(len(t[3]) for t in tx),'uniqchars',sum(map(len,U)))
        cc=collections.Counter(c for t in tx for c in t[3] if u12(c)[0]=='{'); print({hex(k):v for k,v in sorted(cc.items())}, collections.Counter(p[2] for p in tx))
        print('badjump',sum(p[3][JMP[p[1]]]>=len(s.LAB) for p in P if p[1] in JMP))
        for p in P[:60]: print('%x|%02x|%d|'%p[:3], ''.join('/' if c==0x800 else u12(c) for c in p[3]) if p[1]==0 else p[3], end='  ')
        print()
