"""Cielo de tormenta: foto 360 de Poly Haven ("overcast_soil", CC0) pasada a una imagen de brillo relativo (raiz) de la mitad de arriba, con detalle fino agregado. Uso: cielo.py <hdr> <salida.jpg>"""
import sys,cv2,numpy as np; h=cv2.imread(sys.argv[1],-1); H=h.shape[0]//2; l=h[:H+6]@np.array([.07,.72,.21],np.float32); l=l/np.median(l); W=4096; T=1024; l=cv2.resize(l[:H],(W,T),interpolation=cv2.INTER_CUBIC)
el=np.linspace(90,0,T)[:,None]; g=cv2.GaussianBlur(np.hstack([l[:,-300:],l,l[:,:300]]),(0,0),24)[:,300:-300]; l=g*np.clip(l/g,.3,3)**1.45 # nubes mas marcadas
r=np.random.default_rng(5); d=np.zeros((T,W),np.float32)
for k,a in ((64,.5),(128,.35),(256,.22),(512,.13)):
    n=r.normal(size=(k//2+1,k)).astype(np.float32); n=np.hstack([n,n[:,:4]]); d+=a*cv2.resize(n,(W+4*W//k,T),interpolation=cv2.INTER_CUBIC)[:,:W]
b=np.abs(l-cv2.GaussianBlur(l,(0,0),6)); b=cv2.GaussianBlur(b,(0,0),14); l*=1+np.clip(d,-2,2)*np.clip(b*2.2,.02,.16)
l=np.clip(l,.03,3.4); cv2.imwrite(sys.argv[2],(np.sqrt(l/3.4)*255).astype(np.uint8),[1,93]); print(l.min(),l.max(),np.median(l)); cv2.imwrite('/tmp/v.jpg',cv2.resize((np.sqrt(np.clip(l/2.4,0,1))*255).astype(np.uint8),(1800,450)))
