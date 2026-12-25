"""Opšti i crveni bljeskovi (WCAG 2.3.1): najviše u bilo kojoj sekundi, sa mestima iznad praga."""
import subprocess,sys,numpy as np
v=sys.argv[1]; od=float(sys.argv[2]) if len(sys.argv)>2 else 0; tr=['-t',sys.argv[3]] if len(sys.argv)>3 else []
p=subprocess.run(['ffmpeg','-v','error','-ss',str(od),'-i',v,*tr,'-vf','scale=96:54:flags=area,format=rgb24','-f','rawvideo','-'],stdout=subprocess.PIPE).stdout
a=np.frombuffer(p,np.uint8).reshape(-1,54,96,3).astype(np.float32)/255; a=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)
Y=a@np.array([.2126,.7152,.0722],np.float32); n=len(Y)
crv=(a[...,0]/(a.sum(-1)+1e-6)>=.8); R=np.clip((a[...,0]-a[...,1]-a[...,2])*320,0,None)
def broj(X,prag,uslov):
    # za svaki piksel prati lokalne ekstreme: promena >= prag od poslednjeg ekstrema suprotnog smera
    ref=X[0].copy(); smer=np.zeros(X[0].shape,np.int8); dog=np.zeros((n,)+X[0].shape,np.int8)
    for i in range(1,n):
        d=X[i]-ref; u=(d>=prag)&(smer<=0)&uslov(i,ref); s=(d<=-prag)&(smer>=0)&uslov(i,ref)
        dog[i][u]=1; dog[i][s]=-1; smer[u]=1; smer[s]=-1; pom=u|s|((smer==1)&(d>0))|((smer==-1)&(d<0))|((smer==0)&(np.abs(d)<0)); ref[pom]=X[i][pom]
    g=[(i,1) for i in range(n) if (dog[i]==1).mean()>=.25]+[(i,-1) for i in range(n) if (dog[i]==-1).mean()>=.25]; g.sort(); q=[]
    for i,s in g:
        if not q or q[-1][1]!=s: q.append((i,s))
    k=[i for i,_ in q]; c=np.array([sum(1 for i in k if j<=i<j+24)/2 for j in range(n)]); return c,k
for ime,X,pr,us in (('opsti',Y,.10,lambda i,r:np.minimum(Y[i],r)<.80),('crveni',R,20,lambda i,r:crv[i]|crv[i-1])):
    c,k=broj(X,pr,us); m=c.max(); mesta=[]
    for j in np.where(c>2.5)[0]:
        if not mesta or j-mesta[-1][1]>24: mesta.append([j,j])
        else: mesta[-1][1]=j
    print(f'{ime}: najvise {m:.1f}/s kod {od+c.argmax()/24:.1f} s | >2.5/s:',[(round(od+a_/24,1),round(od+b_/24+1,1)) for a_,b_ in mesta],flush=True)
