"""석세스 번역 모으기: load() -> {번호:번역}"""
import re,json
def load():
    T={}
    for p in ['reuse']+['s%d'%i for i in range(8)]+['fix']:
        try: f=open('tr/ko/%s.txt'%p,encoding='utf8')
        except FileNotFoundError: continue
        for l in f:
            m=re.match(r'(\d+)[ \t](.*)$',l.rstrip('\n'))
            if m: T[int(m[1])]=m[2]
    return T
