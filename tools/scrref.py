"""대본을 라벨표 말고 직접 가리키는 곳: words(파일,대본) codeptrs(파일,대본)"""
import sys,struct; sys.path.insert(0,'tools')
from lib import FS
def scan(n,at,TB,size):
    b=bytes(FS[n]); base,text,data=struct.unpack_from('>III',b,8); W=lambda o:struct.unpack_from('>I',b,o)[0]
    ce=b.rfind(bytes.fromhex('03e00008'))+8; ws=[]; bad=[]
    for o in range(ce,len(b)-3,4):
        w=W(o)
        if w>>24==3:
            v=w&0xffffff
            if v<TB: (ws if v in at else bad).append((o,v))
            elif v<size: bad.append((o,v))
    pr=[]
    for o in range(0x40,ce,4):
        w=W(o)
        if w>>26==15 and w>>21&31==0 and 0x300<=(w&0xffff)<=0x307:
            r=w>>16&31; hit=[]
            for q in range(o+4,min(o+0x60,ce),4):
                x=W(q)
                if x>>26==9 and x>>21&31==r:
                    im=x&0xffff; v=((w&0xffff)<<16)+(im-0x10000 if im&0x8000 else im); hit.append((q,v&0xffffff))
                    if x>>16&31==r: break
                elif x>>26 in(15,0x23,9,8,0x21,0x25) and x>>16&31==r: break
                elif x>>26==0 and x>>11&31==r and x&63 in(0x21,0x25,0x23): break
            pr.append((o,base+o,r,hit))
    return ws,bad,pr
if __name__=='__main__':
    from script import ST; from pen import PT
    P=ST.parse(); at={p[0] for p in P}; ws,bad,pr=scan(10,at,ST.TB,len(ST.F)); print('석세스 낱말',len(ws),'어긋남',[(hex(o),hex(v)) for o,v in bad][:40])
    print('코드',len(pr),'주소 없음',[hex(a) for o,a,r,h in pr if not h],'여럿',[(hex(a),[hex(v) for q,v in h]) for o,a,r,h in pr if len(h)>1])
    H=[(hex(a),hex(v)) for o,a,r,h in pr for q,v in h if v not in at]; print('경계 아님',len(H),H[:60]); print('경계',sum(1 for o,a,r,h in pr for q,v in h if v in at))
    import itertools
    print([hex(o) for o,v in ws][:6],[hex(o) for o,v in ws][-6:])
    P=PT.parse(); at={p[0] for p in P}
    for n in list(range(6,25)):
        if n==10: continue
        ws,bad,pr=scan(n,at,PT.TB,len(PT.F)); H=[(hex(a),hex(v),v in at) for o,a,r,h in pr for q,v in h]
        if ws or pr: print(n,'낱말',len(ws),len(bad),'코드',H[:60])
