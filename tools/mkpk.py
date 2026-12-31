"""컨트롤러 팩 안내창 문구(meta/pk.json): [파일, 자리, 칸수, 번역]"""
import json
def load(): return [tuple(x) for x in json.load(open('meta/pk.json',encoding='utf8'))]
