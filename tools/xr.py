# python tools/xr.py 낮은주소 높은주소 [파일..] : lui+addiu/lw 로 그 범위를 가리키는 곳, 자료 속 포인터
import sys,struct,pickle
B=pickle.load(open('data/f.pkl','rb'))
def ov(i):
    if i=='boot': return 0x80000400,open('data/orig.z64','rb').read()[0x1000:0x33260]
    b=bytes(B[i]); return struct.unpack_from('>I',b,8)[0],b
def scan(i,lo,hi):
    a,b=ov(i); r={}; out=[]
    for o in range(0,len(b)&~3,4):
        w=struct.unpack_from('>I',b,o)[0]; op=w>>26; rs=w>>21&31; rt=w>>16&31; im=w&0xffff; s=im-65536 if im&0x8000 else im
        if lo<=w<hi: out.append(('ptr',a+o,w)); continue
        if op==15: r[rt]=(im<<16,o); continue
        if op in(9,13,32,33,34,35,36,37,40,41,43) and rs in r and o-r[rs][1]<0x80:
            v=(r[rs][0]+(s if op!=13 else im))&0xffffffff
            if lo<=v<hi: out.append(({9:'addiu',35:'lw',33:'lh',37:'lhu',32:'lb',36:'lbu',40:'sb',41:'sh',43:'sw',13:'ori'}.get(op,op),a+o,v))
            if op==9 and rt!=rs: r.pop(rt,None)
    return out
if __name__=='__main__':
    lo,hi=int(sys.argv[1],16),int(sys.argv[2],16); L=[x if x=='boot' else int(x) for x in sys.argv[3:]] or ['boot']+list(range(6,25))
    for i in L:
        R=scan(i,lo,hi)
        if R: print('파일',i,len(R)); print(' ',' '.join('%s@%x>%x'%x for x in R))
