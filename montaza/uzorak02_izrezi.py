#!/usr/bin/env python3
"""ERĀ · uzorak 02 — iseca likove sa listova (pogled s leđa) u PNG sa providnom pozadinom.

Ulazi: listovi/{otac,majka,era,sestra}.jpg. Izlaz: ledja_*.png za uzorak02_montaza.py.
Pomoćne linije lista se prvo premoste susednim redovima, pa se pozadina briše od ivice ka liku.
"""
import cv2, numpy as np
from PIL import Image
k=2576/2000
def iseci(ime,xa,xb,out):
    a=cv2.imread(f'listovi/{ime}.jpg'); y0,y1=int(140*k),int(1024*k); a=a[y0:y1,int(xa*k):int(xb*k)]
    m=cv2.bilateralFilter(a,7,18,5).astype(np.int16); h,w=m.shape[:2]
    rub=np.concatenate([m[:, :14],m[:, -14:]],1); bg=np.median(rub.reshape(-1,3),0)
    linije=[y for y in range(h) if np.abs(np.median(rub[y],0)-bg).max()>8]
    b=m.copy()                                              # linije zameni redovima iznad i ispod
    g=[]
    for y in linije:
        if g and y-g[-1][-1]<=2: g[-1].append(y)
        else: g.append([y])
    for s in g:
        p,q=max(s[0]-4,0),min(s[-1]+4,h-1)
        for y in range(p,q+1): b[y]=m[p] if y-p<=q-y else m[q]
    d=np.abs(b-bg).max(-1)
    gc=np.full((h,w),cv2.GC_PR_FGD,np.uint8)
    poz=(d<7).astype(np.uint8)
    ff=np.zeros((h+2,w+2),np.uint8); p=cv2.erode(poz,np.ones((3,3),np.uint8))
    for x in range(0,w,5):
        for y in (0,h-1):
            if p[y,x]==1: cv2.floodFill(p,ff,(x,y),2)
    for y in range(0,h,5):
        for x in (0,w-1):
            if p[y,x]==1: cv2.floodFill(p,ff,(x,y),2)
    van=(p==2)
    fg=(~cv2.dilate(van.astype(np.uint8),np.ones((3,3),np.uint8)).astype(bool)).astype(np.uint8)
    fg=cv2.morphologyEx(fg,cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(7,7)))
    n,l,s,_=cv2.connectedComponentsWithStats(fg); fg=(l==1+np.argmax(s[1:,4])).astype(np.uint8)
    al=cv2.GaussianBlur(fg.astype(np.float32),(0,0),1.1); al=np.clip((al-.45)/.4,0,1)
    ys,xs=np.where(fg); r=(max(xs.min()-4,0),max(ys.min()-4,0),xs.max()+5,ys.max()+5)
    im=np.dstack([a[...,::-1],(al*255).astype(np.uint8)])[r[1]:r[3],r[0]:r[2]]
    Image.fromarray(im).save(out); print(out,im.shape,'bg',bg,'linija',len(g))
for ime,xa,xb in (('otac',1165,1460),('majka',1170,1460),('era',1155,1475),('sestra',1155,1465)): iseci(ime,xa,xb,f'ledja_{ime}.png')
W=Image.new('RGB',(1800,1180),(200,120,60)); x=10
for i in ('otac','majka','era','sestra'):
    p=Image.open(f'ledja_{i}.png'); W.paste(p,(x,10),p); x+=p.width+20
W.save('ledja.jpg')
