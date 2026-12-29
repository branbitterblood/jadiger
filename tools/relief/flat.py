# Ложные ступеньки на гладком поле. Высоту пересобираем из перепадов: на ровных местах (на фото нет контура) крутых перепадов быть не может,
# на контурах они остаются. Взвешенная задача Пуассона на сетке 256, поправка переносится на карту 512.
import os,json,sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd
import scipy.sparse as sp
from scipy.sparse.linalg import spsolve
from concurrent.futures import ProcessPoolExecutor
R=os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../img/i/');O=os.environ.get('OUT','out/');S=512;Q=256;G=nd.gaussian_filter;GM=nd.gaussian_gradient_magnitude
def load(k):
    n=np.asarray(Image.open(f'{R}n/{k}.webp').convert('L'),float);H,D=n[:S],n[S:]
    im=Image.open(f'{R}f/{k}.webp').convert('RGBA');w,h=im.size;s=S/max(w,h)
    if s!=1:im=im.resize((round(w*s),round(h*s)),Image.BILINEAR)
    c=Image.new('RGBA',(S,S));c.paste(im,((S-im.width)//2,(S-im.height)//2));p=np.asarray(c,float);return H,D,p[...,:3],p[...,3]
dn=lambda x:x.reshape(Q,2,Q,2).mean((1,3))
def edges(D,P):
    g=np.sqrt(sum(GM(P[...,c],1.5)**2 for c in range(3))/3);d=G(np.abs(D-128),1.5);return np.maximum(g/4.,d/6.)
def step(H,sm):
    gh=GM(H,2.0);t=nd.binary_opening(sm&(gh>2.4),iterations=2);return float((gh*t).sum())/4,t
def fix(k,M0=2.0,M1=4.0,we=.02,la=.06,l0=.0004):
    H,D,P,a=load(k);al=nd.binary_erosion(a>200,iterations=7)
    if al.sum()<20000:return None
    E=edges(D,P);e=E>1;chk=al&~nd.binary_dilation(e,iterations=3);s0,t0=step(H,chk)
    if s0<250:return k,s0,s0,0
    h=dn(H);ee=dn(E)>.8;rim=dn((a>200).astype(float))>.5;ee|=rim&~nd.binary_erosion(rim,iterations=9);ed=nd.binary_dilation(ee,iterations=1);A=dn(nd.binary_erosion(a>200,iterations=2).astype(float))>.99;hs=G(h,.8)
    ix=np.arange(Q*Q).reshape(Q,Q);m=GM(h,1.2);f=np.clip((M1-m)/(M1-M0),0,1)
    rows=[];rhs=np.zeros(Q*Q);dg=np.zeros(Q*Q);I=[];J=[];V=[]
    for ax in(0,1):
        s1=(slice(1,None),slice(None)) if ax==0 else (slice(None),slice(1,None));s2=(slice(None,-1),slice(None)) if ax==0 else (slice(None),slice(None,-1))
        i,j=ix[s1].ravel(),ix[s2].ravel();q=(~ed[s1]&~ed[s2]).ravel();g=(h[s1]-h[s2]).ravel();ff=np.minimum(f[s1],f[s2]).ravel()
        g=np.where(q,g*ff,g);w=np.where(q,1.,we)
        np.add.at(dg,i,w);np.add.at(dg,j,w);np.add.at(rhs,i,w*g);np.add.at(rhs,j,-w*g);I+=[i,j];J+=[j,i];V+=[-w,-w]
    fld=nd.binary_erosion(~ed&(h<11)&A,iterations=2);fld&=nd.binary_erosion(rim,iterations=8);lb,c=nd.label(fld)
    if c:fld=np.isin(lb,1+np.nonzero(nd.sum(fld,lb,range(1,c+1))>=60)[0])
    lam=np.full((Q,Q),l0);lam[fld]=la;lam[~A]=l0;tg=h.copy()
    dg+=lam.ravel();rhs+=(lam*tg).ravel()
    M=sp.csc_matrix((np.concatenate(V+[dg]),(np.concatenate(I+[ix.ravel()]),np.concatenate(J+[ix.ravel()]))),shape=(Q*Q,Q*Q))
    n=spsolve(M,rhs,permc_spec='MMD_AT_PLUS_A').reshape(Q,Q)
    df=np.asarray(Image.fromarray((n-h).astype(np.float32)).resize((S,S),Image.BICUBIC),float)
    N=np.clip(H+df,0,250);N=np.where((H<11)&(N<14),np.minimum(N,H),N)
    return k,s0,step(N,chk)[0],float(np.abs(H-N)[al].mean()),N,D
def run(k):
    try:
        r=fix(k)
        if r is None:return k,0,0,0
        p=f'{O}{k}.png'
        if len(r)==4:
            if os.path.exists(p):os.remove(p)
            return r
        k,s0,s1,dv,N,D=r;Image.fromarray(np.clip(np.round(np.vstack([N,D])),0,255).astype(np.uint8)).save(p);return k,s0,s1,dv
    except Exception as x:return k,-1,0,str(x)[:90]
if __name__=='__main__':
    os.makedirs(O,exist_ok=True)
    K=sys.argv[1].split(',') if len(sys.argv)>1 else sorted(x[:-5] for x in os.listdir(R+'n') if x.endswith('.webp'))
    with ProcessPoolExecutor() as ex:o=list(ex.map(run,K,chunksize=20 if len(K)>50 else 1))
    if len(K)<60:
        for r in o:print(r[0],*[round(v,1) if not isinstance(v,str) else v for v in r[1:]],end=' | ')
    else:
        json.dump(o,open(O+'res.json','w'));print('ошибок',sum(r[1]<0 for r in o),'исправлено',sum(r[1]>=250 for r in o))
