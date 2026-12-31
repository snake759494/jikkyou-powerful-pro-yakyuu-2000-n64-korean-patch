"""드라마틱 페넌트 대본(파일 260): 석세스와 같은 12비트, 명령 0x4f개. PEN=S 객체"""
from script import *
import script
class PS(S):
    def __init__(s,b):
        F=s.F=bytes(b); s.TB=0x6714; s.LAB=[]
        for o in range(s.TB,len(F)-3,4):
            w=struct.unpack_from('>I',F,o)[0]
            if w>>24!=3: break
            s.LAB.append(w&0xffffff)
        s.LS=set(s.LAB)
    ARG={i:0 for i in range(0x4f)}; NOP=0x4f; JMP={0xa:0,0xb:0,0xd:1}
    ARG[0xa]=ARG[0xb]=1; ARG[0xd]=2
    for i in range(0xe,0x1b): ARG[i]=3; JMP[i]=2
    for i in range(0x1b,0x2a): ARG[i]=5 if i==0x1b else 2
    for i in(0x2a,0x2c,0x32): ARG[i]=1
    def step(s,o,prev):
        F=s.F
        if o&2 and hw(o,F)==0 and (prev is None or prev in(8,0xa,0xc,5,6,7) or o+2 in s.LS): return None,o+2
        t0=o; op=F[o+1]; par=F[o]; o+=2
        if op>=s.NOP: return 0
        if op==0:
            t,o=s.text(o)
            if any(not(c==0 or c==0x800 or 0x80<=c<=0x780 or 0x801<=c<0x900) for c in t): return 0
            return (t0,op,par,t),o
        n=s.ARG[op]; return (t0,op,par,[hw(o+2*i,F) for i in range(n)]),o+2*n
    def look(s,*a): return True
PT=PS(FS[260])
if __name__=='__main__':
    s=PT; P=s.parse(); at={p[0] for p in P}; print('라벨',len(s.LAB),'어긋남',[hex(l) for l in s.LAB if l not in at]); print(hex(s.TB),len(P),s.err and hex(s.err[0]))
    for p in P[-6:]: print('%x|%02x|%d|'%p[:3], ''.join('/' if c==0x800 else u12(c) for c in p[3]) if p[1]==0 else p[3])
    print(max(p[3][s.JMP[p[1]]] for p in P if p[1] in s.JMP))
