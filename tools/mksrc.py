"""대본 -> 번역 원문 tr/in/s0~s7.txt, tr/ids_story.json. 6편 번역과 같은 문장은 tr/ko/reuse.txt 로"""
import json,sys
from script import *
def t12(t): return ''.join('/' if c==0x800 else '_' if c==0 else u12(c) for c in t)
def main(NB=8):
    P=ST.parse(); PX={p[0]:i for i,p in enumerate(P)}
    def called(l):
        i=PX[ST.LAB[l]]; s=''
        for _ in range(12):
            op=P[i][1]
            if op==0: s+=t12(P[i][3])
            elif op==0x30: s+='이름'
            elif op==0xa: i=PX[ST.LAB[P[i][3][0]]]; continue
            elif op in(8,6,7): break
            elif 0xe<=op<=0x1d: 
                if not s: s='?'
                break
            i+=1
        return s
    sid=json.load(open('ref6/tr/ids_story.json',encoding='utf8')); K6={}
    import glob,re
    for p in glob.glob('ref6/tr/ko/s*.txt'):
        for l in open(p,encoding='utf8').read().split('\n'):
            m=re.match(r'(\d+)[ \t](.*)$',l)
            if m: K6[int(m[1])]=m[2].rstrip('\r')
    ids={}; lines=[]; n=0; gap=False; reuse={}
    for p in P:
        if p[0] in ST.LS: gap=True
        if p[1]==0:
            s=t12(p[3])
            if s=='': continue
            if gap and lines and lines[-1]!='': lines.append('')
            gap=False
            if s in ids: lines.append('='+s); continue
            n+=1; ids[s]=n
            if s in sid and sid[s] in K6: reuse[n]=K6[sid[s]]; lines.append('=%s'%s); continue
            lines.append('%d %s'%(n,s))
        elif p[1]==0x30: lines.append('[이름]')
        elif p[1]==0x2e: lines.append('[수]')
        elif p[1]==0x47 or p[1]==0x48: lines.append('[팀]')
        elif p[1]==0xb:
            c=called(p[3][0])
            if c and c!='?': lines.append('[호출:%s]'%c[:16])
        elif p[1]==0x44 and p[2]: lines.append('#%d'%p[2])     # 화자 그림
        elif p[1] in(7,8,0xa): gap=True
    out=[]
    for para in '\n'.join(lines).split('\n\n'):
        L=[l for l in para.split('\n') if l]
        if all(l[0] in '=[#' for l in L): continue
        L=[l for i,l in enumerate(L) if not(i and l==L[i-1])]
        while L and L[-1][0]=='#': L.pop()
        out.append('\n'.join(L))
    json.dump(ids,open('tr/ids_story.json','w',encoding='utf8'),ensure_ascii=False)
    open('tr/ko/reuse.txt','w',encoding='utf8').write(''.join('%d\t%s\n'%x for x in sorted(reuse.items())))
    tot=sum(map(len,out)); acc=0; B=[[] for _ in range(NB)]
    for p in out: B[min(NB-1,acc*NB//tot)].append(p); acc+=len(p)
    for i,b in enumerate(B): open('tr/in/s%d.txt'%i,'w',encoding='utf8').write('\n\n'.join(b)+'\n')
    import re
    print(n,'새로 번역',n-len(reuse),'재사용',len(reuse),'자',tot,[ (sum(1 for x in b for l in x.split('\n') if l[0].isdigit()),sum(map(len,b))) for b in B])
if __name__=='__main__': main()
