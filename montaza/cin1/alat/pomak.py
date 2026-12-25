"""Pomak zvuka u gotovom filmu prema miksu, na četiri mesta (u ms), i razlika u glasnoći."""
import subprocess, sys, numpy as np
from scipy.signal import fftconvolve
def c(f,od):
    p=subprocess.run(['ffmpeg','-v','error','-ss',str(od),'-t','6','-i',f,'-vn','-f','f32le','-ac','1','-ar','48000','-'],stdout=subprocess.PIPE,check=True).stdout
    return np.frombuffer(p,np.float32)
for od in (8,60,150,250):
    a,b=c('miks.wav',od),c(sys.argv[1],od); n=min(len(a),len(b)); a,b=a[:n],b[:n]
    k=fftconvolve(b,a[::-1]); s=k[n-1-9600:n-1+9601]; i=int(np.argmax(s))-9600
    print(f'{od} s: pomak {i/48:.2f} ms, poklapanje {s.max()/np.sqrt((a**2).sum()*(b**2).sum()):.3f}, nivo {20*np.log10(np.sqrt((b**2).mean())/np.sqrt((a**2).mean())):+.1f} dB')
