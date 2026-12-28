"""Choza de madera vieja ("Medieval shack", OpenGameArt, CC0): dos mallas (paredes y techo de tejuelas) con sus texturas, relieve sacado de la foto.
Uso: choza.py <gltf> <paredes.png> <techo.png> <gl.py dir> <public> <texturas originales>"""
import sys,json,numpy as np,cv2; G,PW,PT,GL,PUB,ORI=sys.argv[1:7]; sys.path.insert(0,GL); import gl
M=[q for q in gl.cargar(G) if 'LoD' not in q['n']]; print([(q['m'],len(q['I'])) for q in M]); V=np.vstack([q['V'] for q in M]); e=6.7/np.ptp(V[:,0]) if np.ptp(V[:,0])>np.ptp(V[:,2]) else 6.7/np.ptp(V[:,2]); c=(V.max(0)+V.min(0))/2; c[1]=V[:,1].min(); print('medida',np.ptp(V,axis=0)*e)
for nom,f in (('choza',lambda m:'Roof' not in m),('techo',lambda m:'Roof' in m)):
    vs,ns,us,ix=[],[],[],[]; o=0
    for q in M:
        if not f(q['m']): continue
        for k,t in enumerate(q['I']): pass
        vs.append((q['V']-c)*e);ns.append(q['N']);us.append(q['U']);ix.append(q['I']+o); o+=len(q['V'])
    v,n,u,i=map(np.vstack,(vs,ns,us,ix)); j=json.dumps({'n':len(v),'t':len(i),'huesos':[],'uv':1}).encode(); j+=b' '*((4-len(j)%4)%4); d=np.zeros((len(v),4),np.uint8); d[:,1]=255; u=u.copy(); u[:,1]=1-u[:,1]
    open(f'{PUB}/mallas/{nom}.bin','wb').write(np.uint32(len(j)).tobytes()+j+v.astype(np.float32).tobytes()+np.c_[(n*127).round().astype(np.int8),np.zeros(len(v),np.int8)].tobytes()+d.tobytes()+u.astype(np.float32).tobytes()+i.astype(np.uint32).tobytes()); print(nom,len(v),len(i))
for nom,p,k in (('choza',PW,2.6),('techo',PT,3.2)):
    a=cv2.imread(p)[...,:3]; h,w=a.shape[:2]; W=2048; H=2048 if h>w*.7 else 1024; a=cv2.resize(a,(W,H),interpolation=cv2.INTER_LANCZOS4); g=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY).astype(np.float32)/255; g=g-cv2.GaussianBlur(g,(0,0),40); r=np.random.default_rng(2).normal(size=(H,W)).astype(np.float32); f=cv2.GaussianBlur(r,(0,0),sigmaX=.7,sigmaY=9); f/=f.std(); a=np.clip(a*(1+.045*f[...,None]),0,255).astype(np.uint8); z=cv2.GaussianBlur(g,(0,0),1.1)*1.0+f*.010; x=-cv2.Sobel(z,cv2.CV_32F,1,0,ksize=3)*k; y=cv2.Sobel(z,cv2.CV_32F,0,1,ksize=3)*k; m=np.sqrt(x*x+y*y+1)
    cv2.imwrite(f'{ORI}/{nom}_c.jpg',a,[1,92]); cv2.imwrite(f'{ORI}/{nom}_n.jpg',np.dstack([np.clip(225-g*120,150,250),(y/m*.5+.5)*255,(x/m*.5+.5)*255]).astype(np.uint8),[1,92])
