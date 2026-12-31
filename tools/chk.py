"""chk.py <묶음 이름> : tr/in/X.txt 와 tr/ko/X.txt 검사"""
import sys,re
sys.stdout.reconfigure(encoding='utf8')
OKC=set('×÷ !"#%&\'()*+,-./0123456789:;<=>?ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz~_「」♪♡→←↑↓▲▼●○★%')
TAG=re.compile(r'\{(은|이|을|과|로|아|이다)\}')
def load(p):
    D={}
    for l in open(p,encoding='utf8').read().split('\n'):
        m=re.match(r'(\d+)[ \t](.*)$',l)
        if m: D[int(m[1])]=m[2].rstrip('\r')
    return D
def w(s): return sum(2 if ord(c)>0x7f or c=='_' else 1 for c in s)
def main(x):
    A=load('tr/in/%s.txt'%x); B=load('tr/ko/%s.txt'%x); e=[]
    for i,s in A.items():
        if i not in B: e.append('%d 없음: %s'%(i,s[:30])); continue
        t=B[i]; q=TAG.sub('가',t)
        bad={c for c in q if c not in OKC and not '가'<=c<='힣' and not 'ㄱ'<=c<='ㅣ'}
        if bad: e.append('%d 못 쓰는 글자 %s: %s'%(i,''.join(sorted(bad)),t[:40]))
        if t.strip()=='' and s.strip('/_')!='': e.append('%d 빈 번역: %s'%(i,s[:30]))
        cs=len(re.findall(r'(?:^|/)_',s)); ct=len(re.findall(r'(?:^|/)_',q))
        if cs>=2 or s.startswith('_'):
            if cs!=ct: e.append('%d 선택지 _ 개수 %d/%d: %s | %s'%(i,cs,ct,s[:40],t[:40]))
            for l in q.split('/'):
                if l.startswith('_') and w(l)>34: e.append('%d 선택지 너무 김: %s'%(i,l))
        if s.endswith('/')!=q.endswith('/'): e.append('%d 끝 줄바꿈 / 불일치: %s | %s'%(i,s[-15:],t[-15:]))
        if s.startswith('/')!=q.startswith('/'): e.append('%d 앞 줄바꿈 / 불일치: %s | %s'%(i,s[:15],t[:15]))
        if w(q)>w(s)*1.35+8 and len(s)>6: e.append('%d 너무 김(%d>%d): %s'%(i,w(q),w(s),t[:50]))
    for i in B:
        if i not in A: e.append('%d 원문에 없는 번호'%i)
    print('%s: %d개 중 번역 %d, 오류 %d'%(x,len(A),len(B),len(e))); print('\n'.join(e[:60]))
if __name__=='__main__': main(sys.argv[1])
