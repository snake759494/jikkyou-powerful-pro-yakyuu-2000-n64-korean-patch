"""선수 이름표 찾기: 3칸 이름(두 글자는 [가,0,나], 한 글자는 [0,가,0])"""
import re
from lib import *
N=HD('meta/names.json')
INV={}
for k,v in G.items(): INV.setdefault(v,k+1)
def pat(n):
    try: c=[INV[x] for x in n]
    except KeyError: return None
    if len(c)==1: c=[0,c[0],0]
    elif len(c)==2: c=[c[0],0,c[1]]
    elif len(c)!=3: return None
    return struct.pack('>3H',*c)
def nm(b,o): return ''.join('' if c==0 else u(c) for c in struct.unpack_from('>3H',b,o))
def key(b,o):
    v=struct.unpack_from('>3H',b,o); return '#%02x'%v[0] if 0<v[0]<0x7f else nm(b,o)
def good(b,o):
    v=struct.unpack_from('>3H',b,o)
    if 0<v[0]<0x7f: return v[0]%3==1 and v[1]==v[0]+1 and v[2]==v[0]+2
    return any(v) and all(x==0 or 0x81<=x<0x700 for x in v)
def var(b,o,n):
    # 60바이트 레코드, 투수는 뒤에 20바이트(구종) 더
    R=[]
    while len(R)<n and o+6<=len(b) and good(b,o): 
        R.append(o); o+=60
        while o+4<=len(b) and hw(o+2,b)>=0x8000: o+=20
    return R,o
def tables():
    T={231:[60*i for i in range(372) if good(FS[231],60*i)],261:var(FS[261],0,999)[0],6:[0x68984+10*i for i in range(189) if good(FS[6],0x68984+10*i)],25:[10*i for i in range(189) if good(FS[25],10*i)]}
    T[17]=var(FS[17],0x7c10,99)[0]; T[22]=var(FS[22],0xd458,12)[0]
    return T
if __name__=='__main__':
    P={pat(n):n for n in N if n[0]!='#'}; P.pop(None,None); rx=re.compile(b'|'.join(re.escape(x) for x in P),re.S)
    import collections
    for i in range(len(FS)):
        b=bytes(FS[i]); L=[m.start() for m in rx.finditer(b) if m.start()%2==0]
        if len(L)>=3:
            d=collections.Counter(y-x for x,y in zip(L,L[1:])); print(i,len(b),len(L),hex(L[0]),hex(L[-1]),[(hex(a),n) for a,n in d.most_common(4)])
