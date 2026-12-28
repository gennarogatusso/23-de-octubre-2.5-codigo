"""Suelo de treboles: miles de matitas escaneadas (Poly Haven, CC0) vistas desde arriba, en una baldosa que se repite sin costura.
Uso: suelo_trebol.py <dl/ph/m> <gl.py dir> <hojarasca original.jpg> <salida sin extension>"""
import sys,numpy as np,cv2,math; from numba import njit
SRC,GL,BAJO,OUT=sys.argv[1:5]; sys.path.insert(0,GL); import gl
S=4096; LADO=1.10; e=S/LADO; rng=np.random.default_rng(23); n='shrub_sorrel_01'
@njit(cache=True)
def pinta(P,N,U,I,T,Z,C,NO,S,br):
    H,W=T.shape[:2]
    for t in range(len(I)):
        a,b,c=I[t]; x0,y0=P[a,0],P[a,1]; x1,y1=P[b,0],P[b,1]; x2,y2=P[c,0],P[c,1]; d=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if abs(d)<1e-9: continue
        for y in range(int(np.floor(min(y0,y1,y2))),int(max(y0,y1,y2))+2):
            for x in range(int(np.floor(min(x0,x1,x2))),int(max(x0,x1,x2))+2):
                px,py=x+.5,y+.5; w1=((px-x0)*(y2-y0)-(x2-x0)*(py-y0))/d; w2=((x1-x0)*(py-y0)-(px-x0)*(y1-y0))/d; w0=1-w1-w2
                if w0<-.02 or w1<-.02 or w2<-.02: continue
                z=w0*P[a,2]+w1*P[b,2]+w2*P[c,2]; X,Y=x%S,y%S
                if z>Z[Y,X]:
                    Z[Y,X]=z; u=(w0*U[a,0]+w1*U[b,0]+w2*U[c,0])%1.; v=(w0*U[a,1]+w1*U[b,1]+w2*U[c,1])%1.; q=T[min(H-1,int(v*H)),min(W-1,int(u*W))]
                    for k in range(3): C[Y,X,k]=min(255,q[k]*br); NO[Y,X,k]=w0*N[a,k]+w1*N[b,k]+w2*N[c,k]
M={q['n'][-1]:q for q in gl.cargar(f'{SRC}/{n}/2k/{n}_2k.gltf')}; T=cv2.imread(f'{SRC}/{n}/2k/textures/{n}_diff_2k.jpg'); Z=np.full((S,S),0.,np.float32); C=cv2.resize(cv2.imread(BAJO),(S,S),interpolation=3); C=(C*.42).astype(np.uint8); NO=np.zeros((S,S,3),np.float32); NO[...,1]=1
for q in M.values(): # triangulos de flor y de tallo de flor
    u=q['U'][q['I']].mean(1)%1; t=T[(u[:,1]*2047).astype(int),(u[:,0]*2047).astype(int)].astype(int); q['fl']=(t[:,2]>t[:,1]*1.12)&(t[:,0]>t[:,1]*.95)
K=1700; no='bdcfbdcfghij'
for i in range(K):
    q=M[no[i%len(no)]]; V=q['V']; V=V-[(V[:,0].max()+V[:,0].min())/2,V[:,1].min(),(V[:,2].max()+V[:,2].min())/2]; a=rng.uniform(0,6.28); c,s=math.cos(a),math.sin(a); R=np.array([[c,0,s],[0,1,0],[-s,0,c]]); k=rng.uniform(1.0,1.75) if i%3 else rng.uniform(1.6,2.2); V=V@R.T*k; o=rng.random(2)*LADO
    P=np.c_[(V[:,0]+o[0])*e,(V[:,2]+o[1])*e,V[:,1]+rng.uniform(.0,.02)]; Nn=(q['N']@R.T).astype(np.float64); Nn*=np.where(Nn[:,1:2]<0,-1,1); pinta(P,Nn,q['U'].astype(np.float64),q['I'] if rng.random()<.10 else q['I'][~q['fl']],T,Z,C,NO,S,float(rng.uniform(.78,1.18)))
print('cubierto',(Z>0).mean().round(3)); b=lambda im,r: cv2.resize(np.tile(cv2.GaussianBlur(np.pad(cv2.resize(im,(1024,1024),interpolation=cv2.INTER_AREA),64,'wrap'),(0,0),r)[64:-64,64:-64],(1,1)),(S,S),interpolation=1)
h=Z/np.percentile(Z,99); ao=np.clip(.30+.75*h,0,1)*np.clip(1+(Z-b(Z,7))*16,.45,1.15); D=lambda x: cv2.resize(x,(2048,2048),interpolation=cv2.INTER_AREA)
c=D(np.clip(C*np.clip(.55+.5*ao,0,1.1)[...,None],0,255).astype(np.uint8)); N=NO/np.maximum(np.linalg.norm(NO,axis=2,keepdims=True),1e-6); r=np.where(Z>0,140,215).astype(np.uint8)
cv2.imwrite(OUT+'_c.jpg',c,[1,94]); cv2.imwrite(OUT+'_n.jpg',D(np.dstack([r,(-N[...,2]*.75*.5+.5)*255,(N[...,0]*.75*.5+.5)*255]).clip(0,255).astype(np.uint8)),[1,93]); cv2.imwrite('/tmp/v.jpg',np.hstack([cv2.resize(np.tile(c,(2,2,1)),(900,900),interpolation=cv2.INTER_AREA),c[:900,:900]]))
