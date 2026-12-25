"""Uloge: svaka replika = foneme -> Kokoro -> WORLD (visina, formanti, naglasak, šapat, plač)."""
import warnings; warnings.filterwarnings('ignore')
import sys, json, pyworld as pw
from govor import *
def oblik(a,sr,visina=1.0,formant=1.0,raspon=1.0,sapat=0.0,drhtaj=0.0,vika=0.0,luk=None):
    f,t=pw.harvest(a,sr,f0_floor=60,f0_ceil=700,frame_period=5); sp=pw.cheaptrick(a,f,t,sr); ap=pw.d4c(a,f,t,sr)
    v=f>0; m=np.exp(np.log(f[v]).mean()) if v.any() else 150
    g=f.copy(); g[v]=m*visina*(f[v]/m)**raspon
    n=len(f); x=np.linspace(0,1,n)
    if luk is not None: g[v]*=np.interp(x,*luk)[v]
    if drhtaj:
        r=np.random.default_rng(3); w=np.sin(2*np.pi*6.3*t+2*np.sin(2*np.pi*.9*t))+.6*np.convolve(r.normal(0,1,n),np.ones(9)/9,'same')*3
        g[v]*=(1+drhtaj*w)[v]
    if formant!=1:
        k=sp.shape[1]; q=np.arange(k)/formant
        sp=np.array([np.exp(np.interp(q,np.arange(k),np.log(s+1e-16))) for s in sp]); ap=np.array([np.interp(q,np.arange(k),s) for s in ap])
    if vika:
        fr=np.linspace(0,sr/2,sp.shape[1]); sp=sp*(10**(vika*np.interp(fr,[0,300,1000,3000,5000,12000],[-4,-2,3,8,5,0])/10))[None]
        ap=np.clip(ap+.10*vika*np.interp(fr,[0,2000,6000,12000],[0,.4,1,1])[None],0,1)
    if sapat:
        ap=ap*(1-sapat)+sapat; fr=np.linspace(0,sr/2,sp.shape[1]); sp=sp*(10**(sapat*np.interp(fr,[0,250,800,4000,12000],[-22,-14,0,4,2])/10))[None]
        if sapat>=.99: g[:]=0
    y=pw.synthesize(g,np.ascontiguousarray(sp),np.ascontiguousarray(ap),sr,5.0)
    return y
def rez(a,sr):
    e=np.sqrt(np.convolve(a**2,np.ones(int(sr*.01))/int(sr*.01),'same')); i=np.where(e>e.max()*.025)[0]; p=int(.03*sr)
    a=a[max(i[0]-p,0):i[-1]+p].copy(); n=int(.012*sr); a[:n]*=np.linspace(0,1,n); a[-n:]*=np.linspace(1,0,n); return a
OTAC={'jm_kumo':1.0}; MAJKA={'jf_gongitsune':.55,'jf_alpha':.45}; SESTRA='jf_tebukuro'; ERA='jf_nezumi'
VODJA={'jm_kumo':.6,'am_onyx':.4}; KRIM={'jm_kumo':.55,'am_fenrir':.45}; COVEK={'jm_kumo':.6,'zm_yunyang':.4}
INSP={'jm_kumo':.65,'bm_george':.35}; POLIC={'jf_alpha':.6,'jf_gongitsune':.4}
R=[ # ime, tekst, glas, brzina, WORLD
('sestra1','うさぎさん！',SESTRA,1.0,dict(visina=1.02,formant=1.17,raspon=1.25)),
('sestra2','かわいい！',SESTRA,.92,dict(visina=1.05,formant=1.17,raspon=1.3)),
('otac1','さあ、もう少ししたら、帰ろうか。',OTAC,.86,dict(visina=1.10,raspon=1.15)),
('razglas','お客様は、直ちに、館外へ、避難してください。','jf_alpha',.80,dict(visina=.86,raspon=.75)),
('otac2a','エラ！ミカ！置いていけ！',OTAC,1.0,dict(visina=1.42,raspon=1.3,vika=.9)),
('otac2b','また今度、来よう。',OTAC,1.05,dict(visina=1.28,raspon=1.2,vika=.5)),
('otac2c','早く！',OTAC,1.05,dict(visina=1.6,raspon=1.3,vika=1.0)),
('vodja1','死にたくなければ、床に伏せろ。',VODJA,.80,dict(visina=.88,formant=.92,raspon=.8)),
('vodja2','動いたやつは、死ぬ。',VODJA,.72,dict(visina=.82,formant=.92,raspon=.7)),
('majka1','頭を、上げちゃだめ！',MAJKA,1.08,dict(visina=1.02,raspon=1.25,sapat=.30,vika=.5)),
('majka2','絶対に、だめ！',MAJKA,1.02,dict(visina=1.08,raspon=1.3,sapat=.30,vika=.6)),
('era1','これは、本当じゃない。',ERA,.86,dict(visina=1.28,formant=1.13,raspon=.85,sapat=.35)),
('era2','目が、覚めるんだ。',ERA,.80,dict(visina=1.25,formant=1.13,raspon=.8,sapat=.40)),
('krim1','動くなと言っただろう！',KRIM,1.12,dict(visina=1.30,formant=.96,raspon=1.35,vika=1.0)),
('covek','お願いです、私は……',COVEK,.95,dict(visina=1.32,raspon=1.1,drhtaj=.035,sapat=.22)),
('krim2','黙れ、マイクで話してるんだ！',KRIM,1.10,dict(visina=1.22,formant=.96,raspon=1.3,vika=.8)),
('krim3','全員、伏せろと言ったはずだ。',KRIM,1.0,dict(visina=1.05,formant=.96,raspon=1.15,vika=.4)),
('krim4','最初の、お利口さんだ。',KRIM,.84,dict(visina=1.0,formant=.96,raspon=1.35)),
('krim5','お前ら全員の、見せしめになる。',KRIM,.84,dict(visina=.92,formant=.96,raspon=1.2)),
('otac3','もしもし、警察ですか。',OTAC,1.0,dict(sapat=1.0)),
('otac4','黒いお前！',OTAC,.95,dict(visina=1.42,raspon=1.3,vika=1.0)),
('otac5','卑怯もの！',OTAC,.92,dict(visina=1.40,raspon=1.35,vika=1.0)),
('otac6','武器がなきゃ、何も。',OTAC,1.05,dict(visina=1.36,raspon=1.3,vika=.9)),
('vodja3','新しい、見せしめだ！',VODJA,.85,dict(visina=.98,formant=.92,raspon=1.3,vika=.5)),
('era3','ママ。',ERA,.72,dict(visina=1.34,formant=1.13,raspon=1.2,drhtaj=.045,sapat=.25)),
('era4','ミカ！',ERA,.78,dict(visina=1.32,formant=1.13,raspon=1.2,drhtaj=.05,sapat=.3)),
('era5','嫌だ！',ERA,.95,dict(visina=1.75,formant=1.13,raspon=1.4,vika=1.2,drhtaj=.02)),
('era6','戻ってこい！',ERA,.88,dict(visina=1.72,formant=1.13,raspon=1.4,vika=1.2,drhtaj=.03)),
('insp1','もう大丈夫だ、坊や。',INSP,.78,dict(visina=.98,raspon=1.1,sapat=.12)),
('insp2','もう、安全だ。',INSP,.76,dict(visina=.95,raspon=1.0,sapat=.15)),
('polic1','亡くなったのは、三人だけです。',POLIC,.84,dict(visina=.88,raspon=.85,sapat=.25)),
('polic2','この子の、家族です。',POLIC,.78,dict(visina=.85,raspon=.85,sapat=.3)),
('insp3','なんてことだ。',INSP,.70,dict(visina=.90,raspon=.9,sapat=.35)),
]
if __name__=='__main__':
    tr={}
    zel=set(sys.argv[1].split(',')) if len(sys.argv)>1 else None
    for ime,t,g,b,w in R:
        if zel and ime not in zel: continue
        f=fonemi(t); a,sr=sinteza(f,g,b); y=rez(oblik(rez(a,sr),sr,**w),sr); y*=.9/np.abs(y).max(); snimi(f'../glas/{ime}.wav',y,sr)
        x=f0(y,sr); tr[ime]=round(len(y)/sr,2); print(f'{ime:9s} {len(y)/sr:5.2f}s f0 {x[0]:4.0f} ({x[1]:.0f}-{x[2]:.0f})  {f}',flush=True)
