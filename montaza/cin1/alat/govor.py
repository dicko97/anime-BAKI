"""Japanski glasovi za čin I: model Kokoro-82M (hexgrad, Apache 2.0) sa sopstvenim prelaskom sa kane na foneme."""
import re, sys, numpy as np, wave, pyopenjtalk
from kokoro_onnx import Kokoro
import os; D=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'
src=open(D+'alat/misaki_src/misaki/ja.py').read()
ns={}
exec(src[src.index('HEPBURN = {'):src.index('Katakana_Phonetic_Extensions')],ns); T=ns['HEPBURN']
SUT='ゃゅょぁぃぅぇぉ'
def hira(s): return ''.join(chr(ord(c)-96) if 'ァ'<=c<='ヶ' else c for c in s)
def jedan(pk,k,nk):
    if pk and pk+k in T: return T[pk+k]
    if nk and k+nk in T: return ''
    if nk and nk in SUT: return '' if k=='っ' else T[k][:-1]+T[nk]
    if k in SUT: return ''
    if k=='ー': return 'ː'
    if k=='っ': return 'ʔ'
    if k=='ん':
        n=T.get(nk,'')
        if n:
            if n[0] in 'mpb': return 'm'
            if n[0] in 'kɡ': return 'ŋ'
            if n[0] in 'ɲʨʥ': return 'ɲ'
            if n[0] in 'ntdɾz': return 'n'
        return 'ɴ'
    return T.get(k,'')
def fonemi(tekst):
    out=''
    for w in pyopenjtalk.run_frontend(tekst):
        p=hira(w['pron'].replace('’','')); s=w['string']
        if w['pos']=='記号' or p in '、。？！…':
            out=out.rstrip()+{'、':', ','，':', ','。':'. ','！':'! ','？':'? ','…':'… ','—':'— ','─':'— '}.get(s[:1],' '); continue
        out+=''.join(jedan(p[i-1] if i else None,c,p[i+1] if i+1<len(p) else None) for i,c in enumerate(p))+' '
    return re.sub(r'\s+',' ',out).replace('ʔ ','ʔ').replace(' ː','ː').strip()
_k=None
def sinteza(fon,stil,brz=1.0):
    global _k
    if _k is None: _k=Kokoro(D+'alat/kokoro.onnx',D+'alat/voices.bin')
    if isinstance(stil,dict): st=sum(_k.get_voice_style(n)*w for n,w in stil.items())
    else: st=_k.get_voice_style(stil)
    a,sr=_k.create(fon,voice=st,speed=brz,is_phonemes=True); return np.asarray(a,np.float64),sr
def f0(a,sr):
    v=[]; n=int(sr*.05)
    for s in range(0,len(a)-n,n//2):
        x=a[s:s+n]*np.hanning(n)
        if np.sqrt((x**2).mean())<.012: continue
        r=np.correlate(x,x,'full')[n-1:]; lo,hi=int(sr/600),int(sr/65); k=lo+np.argmax(r[lo:hi])
        if r[k]>.5*r[0]: v.append(sr/k)
    return (np.median(v),np.percentile(v,10),np.percentile(v,90)) if v else (0,0,0)
def snimi(f,a,sr):
    w=wave.open(f,'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(a,-1,1)*32767).astype('<i2').tobytes()); w.close()
