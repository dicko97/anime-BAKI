# Po tri kadra iz svake scene (početak, sredina, kraj) krupnije, za završni pregled crteža.
import cv2,sys,re,os,numpy as np
from concurrent.futures import ProcessPoolExecutor
os.chdir(os.path.dirname(os.path.abspath(__file__))+'/..')
def red(a):
    k,b=a; R=[]
    for j in range(b):
        c=cv2.VideoCapture(f'role/{k}.mkv'); n=int(c.get(7)); q=(j+.5)/b; c.set(1,int(n*q)); ok,f=c.read(); f=cv2.resize(f,(800,450),interpolation=cv2.INTER_AREA); f=np.clip(255*(f/255.)**.72,0,255).astype(np.uint8); cv2.putText(f,f'{k} {n*q/24:.1f}',(8,22),0,.65,(0,255,255),2,cv2.LINE_AA); R.append(f)
    return R
if __name__=='__main__':
    iz,*S=sys.argv[1:]; S=[(s.split(':')[0],int(s.split(':')[1]) if ':' in s else 3) for s in S]
    with ProcessPoolExecutor(3) as e: L=[f for r in e.map(red,S) for f in r]
    while len(L)%3: L.append(np.zeros_like(L[0]))
    cv2.imwrite(iz,np.vstack([np.hstack(L[i:i+3]) for i in range(0,len(L),3)]),[1,84])
