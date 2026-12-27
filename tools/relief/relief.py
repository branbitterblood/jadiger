import cv2,numpy as np,sys,os
from scipy import ndimage as ni
from scipy.fft import dctn,idctn
from depth import depth,load
G=lambda x,s:cv2.GaussianBlur(x,(0,0),s)
yy,xx=np.mgrid[0:512,0:512];RR0=np.hypot(xx-255.5,yy-255.5)/256
import json,re
_x=open('../../public/index.html',encoding='utf-8').read();SH={int(k):json.loads(v) for k,v in re.findall(r'"(\d+)":(\{"ar"[^{}]*\})',_x[_x.index('const SHAPES = '):_x.index('const loadShapes')])}
def loads(i,s,bg=128):   # фигурная монета: настоящие пропорции, поля до квадрата 512
    m=cv2.imread(f'../../img/i/f/{i}{s}.webp',-1);ar=SH[i]['ar'];w,h=(512,round(512/ar)) if ar>=1 else (round(512*ar),512)
    m=cv2.resize(m,(w,h),interpolation=cv2.INTER_AREA if m.shape[1]>=w and m.shape[0]>=h else cv2.INTER_CUBIC);o=np.zeros((512,512,4),np.uint8);y,x=(512-h)//2,(512-w)//2;o[y:y+h,x:x+w]=m
    a=o[...,3:]/255.;return (o[...,:3]*a+bg*(1-a)).astype(np.uint8),o[...,3]
def ld(i,s,bg=128): return loads(i,s,bg) if i in SH else load(i,s,bg=bg)
def ring(i,al):   # «радиус» точки: 1 на краю, меньше к середине — по расстоянию до края самой формы
    if i not in SH: return RR0
    a=cv2.copyMakeBorder((al>128).astype(np.uint8),1,1,1,1,cv2.BORDER_CONSTANT);d=cv2.distanceTransform(a,cv2.DIST_L2,5)[1:-1,1:-1];ar=SH[i]['ar'];return 1-d/(256*min(ar,1/ar))
def poisson(gx,gy):
    f=np.zeros_like(gx);f[:,:-1]+=gx[:,:-1];f[:,1:]-=gx[:,:-1];f[:-1]+=gy[:-1];f[1:]-=gy[:-1]
    F=dctn(f,norm='ortho');h,w=f.shape;L=2*np.cos(np.pi*np.arange(w)/w)[None]+2*np.cos(np.pi*np.arange(h)/h)[:,None]-4;L[0,0]=1;F/=L;F[0,0]=0;return idctn(F,norm='ortho')
def dep(im):   # среднее по цвету, серому и зеркалу — устойчивее к краске
    g=cv2.cvtColor(im,6);g3=np.dstack([g]*3);r=[]
    for a in (im[...,::-1],g3):
        for f in (0,1):
            d=depth(np.ascontiguousarray(a[:,::-1]) if f else a);d=d[:,::-1] if f else d;r.append((d-np.median(d))/(d.std()+1e-6))
    return np.mean(r,0).astype(np.float32)
NOF=set('30b 58b 53b 131b 7b 9b 256b 277b 269b 199b 2a 43a 106a 107a 109a 108a 111a 33a 146a 123a 137a 173a 32a 74a 292a 282a 240a 221a 218a 249a 293a 549a 569a 507a 563a 303b 405b 423b 423a 354a 303a 278a 217a 224b 224a'.split())   # здесь лицо того же тона, что фон: фон не выделяем
PRINT=set('278b 287a 302b 319b 325b 329b 337b 248b 31b 257b'.split())   # картина напечатана на ровной поверхности: рельефа почти нет
NOF|=PRINT
NOF|=set('10021a 10015b 10016b 10014b 10074a 10075a 10076a 10079a 10080a 10081a 10082a 10083a 10051b 10096a 10094a 10095a 10007b 10008b'.split())
FO={}   # тот же рисунок, но снимок хуже: границы фона берём с хорошего снимка, совмещая картинки
for q,l in {'10082b':'10079b 10080b 10083b 10078b','10086b':'10085b 10087b','10091b':'10093b','10054b':'10055b 10057b 10061b 10063b 10067b 10070b 10059b 10065b 10071b 10073b'}.items():
    for k in l.split(): FO[k]=q
def warpF(i,s,im):
    src=FO[f'{i}{s}'];j,z=int(src[:-1]),src[-1];o=ld(j,z)[0];e=lambda m:(lambda g:G(np.hypot(cv2.Sobel(g,5,1,0),cv2.Sobel(g,5,0,1)),3))(G(cv2.cvtColor(m,6).astype(np.float32)/255,1.5));A,B=e(im),e(o);A/=A.std();B/=B.std()
    M=np.eye(2,3,dtype=np.float32);c,M=cv2.findTransformECC(A,B,M,cv2.MOTION_AFFINE,(3,200,1e-6),(RR0<.93).astype(np.uint8),5);print(i,s,'<-',src,'совпадение',round(c,3),np.round(M,3).tolist(),flush=True)
    F=build(j,z)[1].astype(np.float32);return cv2.warpAffine(F,M,(512,512),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP)>.5
def build(i,s,dbg=False):
    im,al=ld(i,s);RR=ring(i,al);mk=(al>128)&(RR<.985);inn=RR<.93;L=cv2.cvtColor(im,6).astype(np.float32)/255
    lab=cv2.cvtColor(im.astype(np.float32)/255,cv2.COLOR_BGR2LAB);ch=G(np.hypot(lab[...,1],lab[...,2]),1.2)
    # ---- фон: гладкий, большой, на глубине не выше окружения ----
    c=f'cache/{i}{s}.npy';D=np.load(c).astype(np.float32) if os.path.exists(c) else dep(im);np.save(c,D)
    lo,hi=np.percentile(D[inn],[2,98]);D=(D-lo)/(hi-lo)
    # ложная «чаша»: глубина растёт к краю одинаково со всех сторон — у плоской монеты так не бывает
    ri=np.clip((RR*64).astype(int),0,63);pr=[np.percentile(D[ri==k],35) if (ri==k).sum()>8 else None for k in range(63)];f0=next(v for v in pr if v is not None);q=f0;pr=[(q:=v if v is not None else q) for v in pr];pr=np.array(pr+[0]);pr[63]=pr[62];pr[:12]=np.median(pr[:12]);pr=ni.gaussian_filter1d(pr,2.5);rise=pr-np.minimum.accumulate(pr);D=D-np.interp(RR*64-.5,np.arange(64),rise).astype(np.float32)
    m=G(L,2.2);sd=np.sqrt(np.maximum(G(L*L,2.2)-m*m,0));gr=np.hypot(cv2.Sobel(G(L,1),5,1,0),cv2.Sobel(G(L,1),5,0,1))/8
    sm=(sd<.032)&(gr<.012)&inn;lb,n=ni.label(ni.binary_opening(sm,iterations=2));F=np.zeros_like(sm)
    ar=np.bincount(lb.ravel());Dl=G(D,1);Dlow=ni.percentile_filter(cv2.resize(Dl,(128,128)),20,size=45);Dlow=cv2.resize(Dlow.astype(np.float32),(512,512))
    # главный фон — самый большой гладкий участок, лежащий ниже окружения; остальное должно совпасть с ним по яркости и глубине
    o=[k for k in np.argsort(-ar[1:])[:40]+1 if ar[k]>700 and np.median((Dl-Dlow)[lb==k])<.16]
    if o:
        o.sort(key=lambda k:-ar[k]*(1.3-np.median(Dl[lb==k])));q=lb==o[0];v0=np.median(L[q]);yq,xq=np.nonzero(q);A=np.c_[np.ones(len(xq)),xq/512,yq/512]
        p=np.linalg.lstsq(A,Dl[q],rcond=None)[0];pl=np.clip(p[0]+p[1]*xx/512+p[2]*yy/512,Dl[q].min(),Dl[q].max());ok=lambda q,tl:abs(np.median(L[q])-v0)<tl and np.median((Dl-pl)[q])<.15
        for k in o:
            q=lb==k
            if ok(q,.13): F|=q
        lv=[v0]
        for k in o:   # поле с плавным переходом яркости: второй большой гладкий участок на той же глубине — тоже поле
            q=lb==k
            if ar[k]>1500 and .13<=abs(np.median(L[q])-v0)<.3 and abs(np.median((Dl-pl)[q]))<.12 and np.median(ch[q])<30: F|=q;lv.append(float(np.median(L[q])))
        near=np.min([np.abs(L-v) for v in lv],0)<.07;f2=near&(sd<.05)&inn&((Dl-pl)<.13)&((Dl-Dlow)<.16);l2,_=ni.label(f2);a2=np.bincount(l2.ravel());F|=(a2[l2]>25)&f2
        for _ in range(4 if s=='b' and i not in (82,85,86,88,91,218,223,249,293) else 0):   # доращиваем поле по соседям: глубина и яркость сравниваются с ближайшим уже найденным фоном
            w0=F.astype(np.float32);gw=G(w0,22)+1e-4;ok2=(gw>.03)&(np.abs(L-G(L*w0,22)/gw)<.05)&(Dl-G(Dl*w0,22)/gw<.08)&(sd<.03)&inn;l2,_=ni.label(ok2|F);F=(ok2&(np.isin(l2,np.unique(l2[F]))))|F
        F=ni.binary_closing(F,iterations=2)&inn;F=cv2.medianBlur(F.astype(np.uint8),5)>0;big=G(F.astype(np.float32),7);F&=~((big<.42)&(sd>.022))   # крапинки на матовой фактуре — не фон
        tx=G(((sd>.018)&(np.abs(m-v0)<.05)&(np.abs(L-v0)<.13)).astype(np.float32),13);F&=tx<.42   # матовая фактура вокруг — это не ровное поле
        l3,_=ni.label(F);F&=np.bincount(l3.ravel())[l3]>150
    if F.sum()<.07*inn.sum() or (o and np.min([np.abs(L[F]-v) for v in lv],0).std()>.06): F[:]=False   # уверенного фона нет — работаем только с деталями
    if f'{i}{s}' in NOF: F[:]=False
    if s=='a' and F.any() and F.sum()<.13*inn.sum() and np.hypot(xx[F].mean()-255.5,yy[F].mean()-255.5)>40: F[:]=False   # герб: поле найдено только с одного бока
    dk=(G(L,1)<.15)&inn
    if f'{i}{s}' not in NOF and dk.sum()>.13*inn.sum():   # чёрное зеркало пруфа — это всегда фон
        q=ni.binary_opening(dk,iterations=1);l3,_=ni.label(q);F=q&(np.bincount(l3.ravel())[l3]>30);pl=0;v0=.03;lv=[v0]
    if f'{i}{s}' in FO: F=warpF(i,s,im)&inn;lv=[float(np.median(L[F]))]
    # ---- крупная форма: сжимаем перепады глубины, как в чеканке ----
    gx=np.diff(D,axis=1,append=D[:,-1:]);gy=np.diff(D,axis=0,append=D[-1:]);g=np.hypot(gx,gy)+1e-9
    a=.012;k=np.minimum(1,(a/g)**.72)                      # крутые обрывы сплющиваются, плавные формы остаются
    k=k*np.clip((g-.0016)/.0022,0,1);Ff=G(F.astype(np.float32),1.5);k=k*(1-Ff);k[~inn]=0
    B=poisson(gx*k,gy*k);w=F&(RR<.9);
    if F.any():   # фон — нулевая плоскость: убираем плавный увод
        S=G(np.where(w,B,0).astype(np.float32),45)/(G(w.astype(np.float32),45)+1e-3);cf=np.clip(G(w.astype(np.float32),45)*6,0,1);B=B-(S*cf+(1-cf)*np.median(B[w]))
    else: B=(B-G(B.astype(np.float32),50))*.6;B=B-np.percentile(B[inn],5)
    B=np.maximum(B,0)*(1-Ff);pk=np.percentile(B[inn],99.5);B/=max(.45,pk) if F.any() else 1.;B*=1 if s=='b' else .3;B*=1-.6*np.clip((RR-.68)/.24,0,1)**1.5
    ch0=np.clip((ch-38)/25,0,1);hue=np.degrees(np.arctan2(lab[...,2],lab[...,1]));paint=G((ch0*(np.abs(hue-85)>32)).astype(np.float32),2.5);B*=1-.55*paint   # цветная печать: форму приглушаем
    # ---- края элементов: подняты над фоном независимо от того, светлее они или темнее ----
    d=cv2.distanceTransform(((~F)&mk).astype(np.uint8),cv2.DIST_L2,5);E=1-np.exp(-d/3.2);E=G(E.astype(np.float32),.8) if F.any() else np.ones_like(B)*.0
    if F.any(): c0=np.clip((np.min([np.abs(G(L,2.5)-v) for v in lv],0)-.02)/.05,0,1);c0=np.maximum(ni.grey_dilation(c0,size=5),np.clip(B/.06,0,1));E=E*G(c0.astype(np.float32),2)   # матовая фактура той же яркости, что фон, — не ступенька
    # ---- мелкие детали: светотень внутри рельефа, без фона и без цветных границ ----
    W=(1-Ff)*mk+1e-3;nb=lambda x,q:G(x*W,q)/G(W,q);l=np.log(L+.06);t=nb(l,.7)-nb(l,7);t=t/(np.sqrt(nb(t*t,22))+.10)
    cg=np.hypot(cv2.Sobel(ch,5,1,0),cv2.Sobel(ch,5,0,1))/8;
    t=np.tanh(t*.8)*(1-Ff)*np.exp(-(cg/7)**2)*(1-.75*paint)
    fade=np.clip((.945-RR)/.02,0,1);A=np.clip((.62*B+.20*E)*fade,0,1.02);T=(.05 if f'{i}{s}' in PRINT else .105 if F.any() else .17)*t*fade;A=A*0 if f'{i}{s}' in PRINT else A;H=fin(A+T)
    if dbg: return im,D,F,B,E,t,H
    return H,F,A,T
def fin(H): H=G(H.astype(np.float32),.6);return np.where(H<0,H*.4,H)
def tiles(A,T,out,q=88):   # компактно: сверху крупная форма, снизу детали; собирается в браузере
    from PIL import Image
    v=np.vstack([A*250,128+T*620]);Image.fromarray(np.clip(np.round(v),0,255).astype(np.uint8)).convert('RGB').save(out,quality=q,method=6)
def untile(f):
    from PIL import Image
    v=np.asarray(Image.open(f).convert('L')).astype(np.float32);return fin(G(v[:512]/250,1.)+(v[512:]-128)/620)
def pack(H,out,n=512):
    H=cv2.resize(H,(n,n),interpolation=cv2.INTER_CUBIC) if n!=512 else H;K=11.0*n/512   # наклон в единицах полумонеты
    q=lambda g:128+127*np.sign(g)*np.sqrt(np.clip(np.abs(g)/2.4,0,1))   # корень: у ровных мест точность выше
    gx=cv2.Sobel(H,5,1,0,ksize=3)/8*K;gy=-cv2.Sobel(H,5,0,1,ksize=3)/8*K
    cv2.imwrite(out,np.clip(np.round(np.dstack([np.clip(H/1.05+.04,0,1)*255,q(gy),q(gx)])),0,255).astype(np.uint8))
def clay(H,l=(-.45,.55,.7)):
    gx=cv2.Sobel(H,5,1,0)/8*11;gy=-cv2.Sobel(H,5,0,1)/8*11;n=np.dstack([-gx,-gy,np.ones_like(H)]);n/=np.linalg.norm(n,axis=2,keepdims=True);l=np.array(l)/np.linalg.norm(l);return np.clip(.12+.95*np.maximum(0,n@l),0,1)
if __name__=='__main__':   # python relief.py 27 25 … → out/ID{a,b}.webp и признак «есть ровное поле» (2) или нет (1)
    os.makedirs('out',exist_ok=True);os.makedirs('cache',exist_ok=True)
    for i in map(int,sys.argv[1:]):
        fl=[]
        for s in 'ab': H,F,A,T=build(i,s);tiles(A,T,f'out/{i}{s}.webp',90);fl.append(2 if F.any() else 1)
        print(i,fl)
