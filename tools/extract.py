"""원본 롬의 파일 760개를 풀어 data/f.pkl 로 저장"""
import sys,struct,pickle; sys.path.insert(0,'tools')
import klz
r=open('data/orig.z64','rb').read(); FT=0x31a94; N=760; F=[]
for n in range(N):
    a,z,b=struct.unpack_from('>III',r,FT+8*n); L=z&0x7fffffff
    F.append(b'' if b<=a or not L or n==N-1 else bytes(klz.dec(r[a:b]))[:L] if z>>31 else r[a:a+L])
pickle.dump(F,open('data/f.pkl','wb')); print(len(F),'개')
