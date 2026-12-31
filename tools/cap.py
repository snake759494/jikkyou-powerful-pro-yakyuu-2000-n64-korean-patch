"""cap.py in.st "명령" : 'a:20 down*3:20 w100 =이름' — '=이름' 자리에서 docs/images/이름.png 저장(576x448)"""
import sys,os; sys.path.insert(0,'tools')
from emu import *
from PIL import Image
D=os.environ.get('CAP','rel/repo/docs/images'); e=Emu(os.environ['ROM']); e.run(1)
if sys.argv[1]!='-': e.load(open('out/'+sys.argv[1],'rb').read())
e.run(2)
for c in sys.argv[2].split():
    if c[0]=='=': i=e.image().convert('RGB').resize((320,237),0).crop((16,7,304,231)); i.resize((576,448),0).save('%s/%s.png'%(D,c[1:]),optimize=True); continue
    if c[0]=='w' and c[1:].isdigit(): e.run(int(c[1:])); continue
    k,w=c.split(':'); n=1
    if '*' in k: k,n=k.split('*'); n=int(n)
    for _ in range(n): e.press(k,3,int(w))
os._exit(0)
