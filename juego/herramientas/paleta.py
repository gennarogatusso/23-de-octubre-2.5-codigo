"""Una sola gama para todo el bosque. Suelos fotografiados de cerca (Poly Haven / ambientCG, CC0) y todas las texturas naturales llevadas
a los mismos verdes apagados, marrones y grises. Uso: python3 paleta.py <texturas originales> <suelos 2K> <texturas del juego>"""
import sys, numpy as np, cv2
from numba import njit, prange
S,X,O=[q.rstrip('/')+'/' for q in sys.argv[1:4]]
@njit(parallel=True,fastmath=True,cache=True)
def tono(im,Lm,con,verde,marron,tope,tira,frio,out):
    # im: BGR 8 bits. Lm: luz media buscada (lineal; 0 = la misma). con: contraste. tope: cuanto puede brillar un punto respecto de la media
    h,w,_=im.shape; lut=np.empty(256,np.float32)
    for i in range(256): c=i/255.; lut[i]=c/12.92 if c<.04045 else ((c+.055)/1.055)**2.4
    s=0.
    for y in prange(h):
        t=0.
        for x in range(w): t+=.0722*lut[im[y,x,0]]+.7152*lut[im[y,x,1]]+.2126*lut[im[y,x,2]]
        s+=t
    m=s/(h*w); g=Lm if Lm>0 else m
    for y in prange(h):
        for x in range(w):
            b,gr,r=lut[im[y,x,0]],lut[im[y,x,1]],lut[im[y,x,2]]; Y=max(1e-4,.0722*b+.7152*gr+.2126*r)
            l=(.4122214708*r+.5363325363*gr+.0514459929*b)**(1/3); mm=(.2119034982*r+.6806995451*gr+.1073969566*b)**(1/3); ss=(.0883024619*r+.2817188376*gr+.6299787005*b)**(1/3)
            L=.2104542553*l+.7936177850*mm-.0040720468*ss; a=1.9779984951*l-2.4285922050*mm+.4505937099*ss; B=.0259040371*l+.7827717662*mm-.8086757660*ss
            C=np.sqrt(a*a+B*B); H=np.degrees(np.arctan2(B,a))%360; k=C/max(L,.05) # saturacion relativa
            v=min(1.,max(0.,(H-88)/22))*min(1.,max(0.,(200-H)/30)); f=min(1.,max(0.,(H-200)/20))*min(1.,max(0.,(330-H)/20)) # cuanto es verde, cuanto es azul
            Ho=verde*v+marron*(1-v); dh=((Ho-H+540)%360)-180; H2=np.radians(H+dh*tira) if f<.5 else np.radians(Ho); km=(.155*v+.115*(1-v))*(1-.75*f); k2=km*(1-np.exp(-k/km))*frio
            Yn=(Y/m)**con; Yn=tope*(1-np.exp(-Yn/tope)) if Yn>1 else Yn; L2=(g*Yn)**(1/3); a2=k2*L2*np.cos(H2); b2=k2*L2*np.sin(H2)
            l_=(L2+.3963377774*a2+.2158037573*b2)**3; m_=(L2-.1055613458*a2-.0638541728*b2)**3; s_=(L2-.0894841775*a2-1.2914855480*b2)**3
            R=4.0767416621*l_-3.3077115913*m_+.2309699292*s_; G=-1.2684380046*l_+2.6097574011*m_-.3413193965*s_; Z=-.0041960863*l_-.7034186147*m_+1.7076147010*s_
            for q,c in ((0,Z),(1,G),(2,R)): c=min(1.,max(0.,c)); c=c*12.92 if c<.0031308 else 1.055*c**(1/2.4)-.055; out[y,x,q]=int(c*255+.5)
def pasa(im,Lm=0,con=.8,verde=122,marron=74,tope=2.6,tira=.75,frio=1.): o=np.empty_like(im); tono(im,Lm,con,verde,marron,tope,tira,frio,o); return o
def nitido(im,k=.2): return cv2.addWeighted(im,1+k,cv2.GaussianBlur(im,(0,0),1.6),-k,0)
def plano(im,k=.75): # saca las manchas grandes, para que no se note la repeticion
    f=im.astype(np.float32); g=cv2.resize(f,(256,256),interpolation=3); g=np.pad(g,((64,64),(64,64),(0,0)),'wrap'); g=cv2.GaussianBlur(g,(0,0),18)[64:-64,64:-64]; g=cv2.resize(g,im.shape[1::-1],interpolation=1); return np.clip(f*(g.mean((0,1))/np.maximum(g,4))**k,0,255).astype(np.uint8)
def micro(c,k=.55): # realza lo chico (hojas, grietas, vetas) sin tocar las manchas grandes
    f=c.astype(np.float32); b=cv2.GaussianBlur(f,(0,0),max(6,c.shape[1]/170)); h=(f-b); q=b+h*(1+k); return np.clip(q,0,255).astype(np.uint8)
def graba(n,c,nor=None,rug=None,ao=None,kn=1.2):
    if ao is not None: c=(c*(ao[...,:1].astype(np.float32)/255)**.45).astype(np.uint8)
    if n not in ('pintura',): c=micro(c)
    cv2.imwrite(O+n+'_c.jpg',c,[1,92]); l=c.astype(np.float32)/255; print(n,'media sRGB',c.reshape(-1,3).mean(0)[::-1].round(0))
    if nor is not None:
        x=(nor[...,2].astype(np.float32)/127.5-1)*kn; y=(nor[...,1].astype(np.float32)/127.5-1)*kn; m=np.maximum(1,np.sqrt(x*x+y*y)/.98); cv2.imwrite(O+n+'_n.jpg',np.dstack([rug[...,0].astype(np.float32),(y/m*.5+.5)*255,(x/m*.5+.5)*255]).clip(0,255).astype(np.uint8),[1,90,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
def suelo(n,b,suf,Lm,**k):
    l=lambda q: cv2.imread(X+b+q); graba(n,pasa(nitido(plano(l(suf[0]))),Lm,**k),l(suf[1]),l(suf[2]),l(suf[3]),1.35)
PH=lambda b:('_diff_2k.jpg','_nor_gl_2k.jpg','_rough_2k.jpg','_ao_2k.jpg')
# suelos: hojarasca, tierra del sendero, pasto de claro, musgo
suelo('bosque','forest_leaves_03',PH(0),.074,con=.62,marron=66,frio=1.05,verde=108); suelo('sendero','forest_ground_04',PH(0),.056,con=.66,marron=64,frio=.95); suelo('pastizal','forrest_ground_01',PH(0),.078,con=.80,verde=116,frio=1.35)
suelo('musgo','Ground037_2K-JPG',('_Color.jpg','_NormalGL.jpg','_Roughness.jpg','_AmbientOcclusion.jpg'),.076,con=1.0,verde=114,frio=1.25)
v=lambda n: cv2.imread(S+n+'_c.jpg'); import shutil
shutil.copy(S+'bosque_n.jpg',O+'agujas_n.jpg'); graba('agujas',pasa(nitido(plano(v('bosque'))),.068,con=.66,tope=2.0,marron=64,frio=1.1))
for n,Lm,k in [('laja',.075,dict(con=.70,frio=.9,tira=.95,verde=84,marron=72)),('ripio',.070,dict(con=.60,frio=.75)),('roca',.090,dict(con=.80,frio=.65)),('roca2',.080,dict(con=.75,frio=.7)),('penon',.10,dict(con=.75,frio=.75)),('rm1',.085,dict(con=.75,frio=.85)),('rm2',.080,dict(con=.75,frio=.85)),
  ('corteza',.062,dict(con=.75,frio=.8)),('muerta',.105,dict(con=.8,frio=.8)),('leno1',.045,dict(con=.8)),('leno2',.060,dict(con=.7,frio=.85)),('rama',.055,dict(con=.75,frio=.85)),('raiz',.035,dict(con=.8)),('astilla',.065,dict(con=.65,frio=.7)),('tocon1',.055,dict(con=.75,frio=.9)),('tocon2',.055,dict(con=.75,frio=.9)),('laura_t',.075,dict(con=.75,frio=.85)),
  ('trebol',.070,dict(con=.80,frio=1.1,verde=118)),('ortiga',.062,dict(con=.75)),('romaza',.066,dict(con=.75)),('chaura',.060,dict(con=.95,frio=1.1)),('neneo',.062,dict(con=.75,frio=.9)),('musguito',.080,dict(con=.75,verde=114,frio=1.15)),('fogon',.085,dict(con=.75,frio=.7)),
  ('choza',.085,dict(con=.95,frio=.7,marron=68)),('techo',.080,dict(con=.95,frio=.55,marron=70)),('tabla',.115,dict(con=.85,frio=.85,marron=68)),('muelle',.060,dict(con=.80,frio=.85,verde=114)),('postes',.075,dict(con=.80,frio=1.0,verde=114)),
  ('laura_h',.058,dict(con=1.0,frio=1.1)),('helecho',.075,dict(con=.8)),('mata',.055,dict(con=.7,frio=.85)),('pasto',.078,dict(con=.75)),('coiron',.085,dict(con=.65,frio=.85)),('flor',.075,dict(con=.7)),('yuyo',.065,dict(con=.7))]:
    if v(n) is None: print('no esta',n); continue
    graba(n,pasa(v(n),Lm,**k))

graba('follaje',pasa(v('copa'),.052,con=1.12,frio=1.25,verde=120)); graba('arrayan',pasa(v('arrayan'),.095,con=.85,marron=60,tira=.85,frio=.95)); graba('treboles',nitido(pasa(v('treboles'),.070,con=.85,verde=118,frio=1.1)))
for n in ('trebol','ortiga','romaza','chaura','neneo','musguito','fogon','tabla','muelle','postes','arrayan','treboles','choza','techo'): shutil.copy(S+n+'_n.jpg',O+n+'_n.jpg')
shutil.copy(S+'copa_n.jpg',O+'follaje_n.jpg')
