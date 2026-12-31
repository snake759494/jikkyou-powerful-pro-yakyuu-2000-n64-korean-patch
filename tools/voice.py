"""음성 등록 화면(파일 11): 가나 입력판·선수 읽기 목록을 한글 소리로 적는다. 음성 장치에 보내는 값은 따로라 그대로."""
import struct
from lib import FS,hw,u
ROW={'あ':'아이우에오','か':'카키쿠케코','さ':'사시스세소','た':'타치츠테토','な':'나니누네노','は':'하히후헤호','ま':'마미무메모','が':'가기구게고','ざ':'자지즈제조','だ':'다지즈데도','ば':'바비부베보','ぱ':'파피푸페포','ら':'라리루레로'}
KR={'あ':'あいうえお','か':'かきくけこ','さ':'さしすせそ','た':'たちつてと','な':'なにぬねの','は':'はひふへほ','ま':'まみむめも','が':'がぎぐげご','ざ':'ざじずぜぞ','だ':'だぢづでど','ば':'ばびぶべぼ','ぱ':'ぱぴぷぺぽ','ら':'らりるれろ'}
S={}
for k in KR: S.update(zip(KR[k],ROW[k]))
S.update({'や':'야','ゆ':'유','よ':'요','わ':'와','を':'오','ん':'응','ー':'ー','ぁ':'아','ぃ':'이','ぅ':'우','ぇ':'에','ぉ':'오','っ':'읏','ゃ':'야','ゅ':'유','ょ':'요'})
def comb(a,b):
    """요음·외래음: き+ゃ -> 캬"""
    s=S[a]; o=ord(s)-0xac00; c=o//588
    t={'ゃ':'ㅑ','ゅ':'ㅠ','ょ':'ㅛ','ぁ':'ㅏ','ぃ':'ㅣ','ぅ':'ㅜ','ぇ':'ㅔ','ぉ':'ㅗ'}[b]; v='ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ'.index(t)
    if a in 'ちじ': v={2:0,17:13,12:8}.get(v,v)
    if a=='ふ' and c==18: c=17   # 파 피 페 포
    if a=='ふ' and b=='ゅ': c=17
    return chr(0xac00+c*588+v*28)
def name(r):
    """선수 읽기 -> 외래어 표기(첫소리 예사소리)"""
    out=''; i=0
    while i<len(r):
        c=r[i]; n=r[i+1] if i+1<len(r) else ''
        if c=='ん' and out: out=out[:-1]+chr(ord(out[-1])+4); i+=1; continue
        if c=='っ' and out: out=out[:-1]+chr(ord(out[-1])+19); i+=1; continue
        if c=='ー': i+=1; continue
        if n and n in 'ゃゅょぁぃぅぇぉ':
            s=comb(c,n) if c!='う' else {'ぃ':'위','ぇ':'웨','ぉ':'워'}[n]; i+=2
        else:
            s='쓰' if c=='つ' else S[c]
            i+=1
            # 장음 おう·うう·おお
            if c=='う' and out and (ord(out[-1])-0xac00)%28==0 and (ord(out[-1])-0xac00)//28%21 in (8,12,13,17,18): continue
            if c=='お' and out and r[i-2] in 'おこそとのほもよろ' : continue
        if not out:
            o=ord(s)-0xac00; k=o//588
            if r[0] in 'かきくけこたちてと': k={15:0,16:3,14:12}.get(k,k); s=chr(0xac00+k*588+o%588)
        out+=s
    return out
FIX={'うぃってむ':'윗템','うぃりー':'윌리','うぉるこっ':'월콧','うるそ':'우르소','えいばっど':'에이배드','えるびら':'엘비라','かるろす':'카를로스','かんばーら':'캄바라','がるべす':'갈베스','ちょん':'정민철','でぃんご':'딩고','たらすこ':'타라스코','はんせる':'한셀','ばとる':'배틀','ばりー':'배리','ぺどらざ':'페드라사','ふらんくり':'프랭클린','ぼーりっく':'볼릭','ぼーる':'볼','ぽーる':'폴','まるせど':'마르세도','まるてぃね':'마르티네스','みらー':'밀러','みらばる':'미라발','めろーに':'멜로니','めんで':'멘데스','べたんこー':'베탄코트','ばんち':'번치','はっかみー':'해카미','らみれず':'라미레스','ろどりご':'로드리고','いのうえ':'이노우에','ふくうら':'후쿠우라','おれらーの':'오렐라노','うぉーれん':'워렌','うぃるそん':'윌슨','うぃん':'윈','くろふぉーど':'크로퍼드','しゅーるすと':'슐스트롬','じょんそん':'존슨','どねるす':'도넬스','くらーく':'클라크','ごめす':'고메스','せるびー':'셀비','でにー':'데니','にーる':'닐','ぶろわーず':'브로워스','ぷりあむ':'풀리엄','まーく':'마크','まっとそん':'맷슨','みんちー':'민치','めい':'메이','りべら':'리베라','れふとうぃっ':'레프트위치','ろーず':'로즈','ちょ':'조성민','そん':'선동열','りー':'이종범','いちろー':'이치로','さぶろー':'사부로','おおしま':'오시마','のぐち':'노구치'}
def apply(b0,rom,M,L,warn=print):
    """L: 길게 소리 부호 코드"""
    put=lambda o,v: struct.pack_into('>H',rom,o,v)
    hw_=lambda o:struct.unpack_from('>H',b0,o)[0]
    k2=lambda s:L if s=='ー' else M[s]
    full={}
    for o in range(0xb4ec,0xb5dc,2):
        c=hw_(o)
        if 0<c<0xffff: full[c]=u(c); put(o,k2(S[u(c)]))
    half={}
    for o in range(0xb5dc,0xb5dc+233*2,2):
        c=hw_(o)
        if c in(0,0x800,0xffff): continue
        half[c]=u(c)[1:]
        if hw_(o+4)==0x800 and hw_(o+2)>0x800 and (o-(0xb5dc if o<0xb6c6 else 0xb6c8))%6==0:
            put(o,M[comb(u(c)[1:],u(hw_(o+2))[1:])]); put(o+2,0x800)
    # 선수 읽기 목록: 행 15칸(머리글자, 빈칸, 이름 7칸, 이름 6칸), 판마다 5행
    names=[]
    for p in range(45):
        a=0xc10c+p*152; assert hw_(a+150)==0xffff
        for r in range(5):
            q=a+r*30
            if hw_(q): put(q,M[S[u(hw_(q))]])
            for x,n in((2,7),(9,6)):
                s=''.join(u(hw_(q+2*(x+i))) for i in range(n) if hw_(q+2*(x+i)))
                if not s: continue
                t=FIX.get(s) or name(s); names.append((s,t)); assert len(t)<=6,(s,t)
                for i in range(n): put(q+2*(x+i),M[t[i]] if i<len(t) else 0)
    # 입력한 읽기: 값표 0x802071c0 을 전각 한글로
    T=0xfc0c
    for i in range(128):
        v=hw_(T+2*i)
        if v==0 or v==0xffff: continue
        if v<0x100: s=u(v+0x80); s='-' if s=='ー' else S.get(s)
        else: s=comb(u(0x800+(v>>8))[1:],u(0x800+(v&255))[1:])
        if s is None: warn('음성표',i,hex(v)); continue
        put(T+2*i,(L if s=='-' else M[s])-0x80)
    q=0x80226558-0x8021ba20
    assert struct.unpack_from('>I',b0,q)[0]==0x2ce10100
    struct.pack_into('>I',rom,q,0x2ce17000)   # 언제나 전각 한 글자
    q=0x80221c98-0x8021ba20   # 발음 조정 화살표 위 글자: 반각 가나로 바꾸던 +0x780 없앰
    assert struct.unpack_from('>I',b0,q)[0]==0x24850780
    struct.pack_into('>I',rom,q,0x24850000)
    return names
if __name__=='__main__':
    import json; M=json.load(open('out/map.json',encoding='utf8'))['M']
    class D(dict):
        def __missing__(s,k): print('빠진 음절',k); return 0x81
    b=bytes(FS[11]); n=apply(b,bytearray(b),D(M),0x149); print(' '.join('%s=%s'%x for x in n))
