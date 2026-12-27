import cv2,numpy as np,onnxruntime as ort
S=ort.InferenceSession('w/dav2s.onnx',providers=['CPUExecutionProvider']);N=S.get_inputs()[0].name
def depth(rgb,out=512):
    x=cv2.resize(rgb,(518,518),interpolation=cv2.INTER_CUBIC).astype(np.float32)/255;x=(x-[.485,.456,.406])/[.229,.224,.225]
    return cv2.resize(S.run(None,{N:x.transpose(2,0,1)[None].astype(np.float32)})[0].squeeze(),(out,out),interpolation=cv2.INTER_CUBIC)
def load(i,s='b',bg=128):
    m=cv2.imread(f'../../img/i/f/{i}{s}.webp',-1);
    if m.shape[2]==3:m=np.dstack([m,np.full(m.shape[:2],255,np.uint8)])
    m=cv2.resize(m,(512,512)) if m.shape[:2]!=(512,512) else m;a=m[...,3:]/255.;return (m[...,:3]*a+bg*(1-a)).astype(np.uint8),m[...,3]
def nz(d,mk): v=d[mk];lo,hi=np.percentile(v,[1,99]);return np.clip((d-lo)/(hi-lo),0,1)*mk
