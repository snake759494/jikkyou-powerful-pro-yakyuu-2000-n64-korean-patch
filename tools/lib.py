import struct,sys,os,pickle,json
sys.stdout.reconfigure(encoding='utf8'); sys.path.insert(0,'tools')
FS=pickle.load(open('data/f.pkl','rb'))
G={int(k):v for k,v in json.load(open('meta/tbl.json',encoding='utf8')).items()}
def u(c):
    if c==0xffff: return '$'
    if c==0x4000: return '/'
    if c==0: return '_'
    if c==0x80: return '　'
    if 0x81<=c<=0x780 and c-1 in G: return G[c-1]
    if c==0x800: return '~ '
    if 0x801<=c<0x900 and (c-0x801+0x80) in G: return '~'+G[c-0x801+0x80]
    return '{%x}'%c
def hw(o,b): return b[o]<<8|b[o+1]
def u12(v): return u(v) if v>=0x80 and v<0xe00 else '{%03x}'%v

class HD(dict):
    """일본어 원문 대신 md5 앞 12자리를 열쇠로 쓰는 표"""
    def __init__(s,*p): import json; super().__init__(json.load(open(p[0],encoding='utf8')) if p else {})
    @staticmethod
    def k(k): import hashlib; return k if k[:1]=='#' else hashlib.md5(k.encode()).hexdigest()[:12]
    def __getitem__(s,k): return super().__getitem__(HD.k(k))
    def __contains__(s,k): return super().__contains__(HD.k(k))
    def get(s,k,d=None): return super().get(HD.k(k),d)
