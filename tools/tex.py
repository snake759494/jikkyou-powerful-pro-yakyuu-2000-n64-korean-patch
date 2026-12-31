"""압축 푼 파일 모음(2000=files(), 6편=files6())과 화면 텍스처 추출"""
import pickle
_D={}
def files():
    if not _D: _D.update({i:bytes(b) for i,b in enumerate(pickle.load(open('data/f.pkl','rb')))})
    return _D
_6={}
def files6():
    if not _6: _6.update({i:bytes(b) for i,b in enumerate(pickle.load(open('data/f6.pkl','rb')))})
    return _6
import numpy as np
from PIL import Image
