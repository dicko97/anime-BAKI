"""Glasnoća po kadrovima, odnos glasa i pozadine, vrh."""
import subprocess,re,json,sys,numpy as np
sys.path.insert(0,'.')
from zalat import P0,TR,ucitaj,filt,SR
from cin1_zvuk import GLAS,TV
from scipy.signal import lfilter
def kfilt(a):  # K-ponderisanje (BS.1770) za 48 kHz
    a=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,0.73248077421585],a,axis=0); return lfilter([1,-2,1],[1,-1.99004745483398,0.99007225036621],a,axis=0)
A=ucitaj('miks.wav'); K=kfilt(A); L=lambda a,b:-.691+10*np.log10((K[int(a*SR):int(b*SR)]**2).mean(0).sum()+1e-12)
print('LUFS po kadru:',' '.join(f'{k}:{L(P0[k],P0[k]+TR[k]):.0f}' for k in TR))
B=kfilt(ucitaj('miks_b.wav')); LB=lambda a,b:-.691+10*np.log10((B[int(a*SR):int(b*SR)]**2).mean(0).sum()+1e-12)
o=[]
for ime,sc,p,*_ in GLAS:
    t=P0[sc]+p; d=len(ucitaj(f'glas/{ime}.wav'))/SR/TV.get(ime,1)
    if ime=='otac6': d=.44
    o.append(f'{ime}:{L(t,t+d):.0f}/{L(t,t+d)-LB(t,t+d):+.0f}')
print('glas LUFS / iznad pozadine:',' '.join(o))
r=subprocess.run(['ffmpeg','-hide_banner','-i','miks.wav','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr
print(' '.join(re.findall(r'(?:I|LRA|Peak):\s+-?[\d.]+ \w+',r[-900:])))
