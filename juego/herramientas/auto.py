"""El auto: "Beetle/Fusca (Version 1)" de soujagah (Sketchfab, CC-BY 4.0), con las cuatro texturas juntas en una, pintura gastada, barro y polvo.
Uso: auto.py <carpeta beetle> <gl.py dir> <public>"""
import sys,json,base64,os,numpy as np,cv2; from numba import njit; from scipy.ndimage import gaussian_filter
B,GL,PUB=sys.argv[1:4]; sys.path.insert(0,GL); import gl
def abre(f): # buffers adentro del json
    j=json.load(open(f'{B}/{f}')); t='/tmp/_auto'; os.makedirs(t,exist_ok=True)
    for i,b in enumerate(j['buffers']):
        if b['uri'].startswith('data:'): open(f'{t}/{i}.bin','wb').write(base64.b64decode(b['uri'].split(',',1)[1])); b['uri']=f'{i}.bin'
    json.dump(j,open(t+'/a.gltf','w')); return gl.cargar(t+'/a.gltf')
CEL={'material.002':0,'material_1':1,'material_2':2,'material_3':3}; ARCH=['material','material_1','material_2','material_3']; S=1024; E=.95
C=np.zeros((S*2,S*2,3),np.float32); N=np.zeros((S*2,S*2,3),np.uint8); MR=np.zeros((S*2,S*2,3),np.uint8); AL=np.ones((S*2,S*2),np.float32); r=lambda im: cv2.resize(im,(S,S),interpolation=cv2.INTER_AREA)
for i,a in enumerate(ARCH):
    y,x=(i//2)*S,(i%2)*S; c=cv2.imread(f'{B}/textures/{a}_baseColor.png',-1); C[y:y+S,x:x+S]=r(c[...,:3]); N[y:y+S,x:x+S]=r(cv2.imread(f'{B}/textures/{a}_normal.png')[...,:3]); MR[y:y+S,x:x+S]=r(cv2.imread(f'{B}/textures/{a}_metallicRoughness.png')[...,:3])
    if c.shape[2]==4: AL[y:y+S,x:x+S]=r(c[...,3])/255.
P=[]
def suma(q,M=np.eye(3),t=(0,0,0)):
    i=CEL[q['m']]; U=q['U']%1.0001; U=np.c_[(U[:,0]*.997+.0015+i%2)/2,(U[:,1]*.997+.0015+i//2)/2]; V=q['V']@M.T+t; V=V*[-1,1,-1]*E; Nn=(q['N']@M.T)*[-1,1,-1]; I=q['I'] if np.linalg.det(M)>0 else q['I'][:,::-1]; P.append(dict(V=V,N=Nn,U=U,I=I))
for q in abre('vehicle.gltf'): suma(q)
ru={k:abre(f'right_tire_{k}.gltf')[0] for k in ('front','back')}; print('rueda',np.ptp(ru['front']['V'],axis=0).round(3)); K=.86
for k,z in (('front',-1.60),('back',.79)):
    for s in (1,-1): suma(ru[k],np.diag([K*.62*s,K,K]),(.655*s,.335,z))
o=0;V=[];Nn=[];U=[];I=[]
for p in P: V.append(p['V']);Nn.append(p['N']);U.append(p['U']);I.append(p['I']+o); o+=len(p['V'])
V=np.vstack(V);Nn=np.vstack(Nn);Nn/=np.linalg.norm(Nn,axis=1,keepdims=True)+1e-9;U=np.vstack(U);I=np.vstack(I)
cu=U[I].mean(1); vid=np.zeros(len(I),bool)
for w in ((1/3,1/3,1/3),(.7,.15,.15),(.15,.7,.15),(.15,.15,.7)): q=(U[I]*np.array(w)[None,:,None]).sum(1); vid|=AL[(q[:,1]*(2*S-1)).astype(int),(q[:,0]*(2*S-1)).astype(int)]<.6
print('vidrio',vid.sum(),'de',len(I))
@njit(cache=True)
def mapa(U,V,N,I,H,Q,W):
    for t in range(len(I)):
        a,b,c=I[t]; x0,y0,x1,y1,x2,y2=U[a,0]*W,U[a,1]*W,U[b,0]*W,U[b,1]*W,U[c,0]*W,U[c,1]*W; d=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if abs(d)<1e-9: continue
        for y in range(max(0,int(min(y0,y1,y2))-1),min(W-1,int(max(y0,y1,y2))+2)):
            for x in range(max(0,int(min(x0,x1,x2))-1),min(W-1,int(max(x0,x1,x2))+2)):
                px,py=x+.5,y+.5; w1=((px-x0)*(y2-y0)-(x2-x0)*(py-y0))/d; w2=((x1-x0)*(py-y0)-(px-x0)*(y1-y0))/d; w0=1-w1-w2
                if w0<-.3 or w1<-.3 or w2<-.3: continue
                for k in range(3): H[y,x,k]=w0*V[a,k]+w1*V[b,k]+w2*V[c,k]; Q[y,x,k]=w0*N[a,k]+w1*N[b,k]+w2*N[c,k]
W=2*S; H=np.zeros((W,W,3),np.float32); Q=np.zeros((W,W,3),np.float32); mapa(U.astype(np.float64),V.astype(np.float64),Nn.astype(np.float64),I,H,Q,W)
rng=np.random.default_rng(4); G=[rng.standard_normal((40,40,40)) for _ in range(2)]; from scipy.ndimage import map_coordinates
ru3=lambda f,g: map_coordinates(G[g],[(H[...,k]*f+20)%38 for k in range(3)],order=1); n1=ru3(3.,0)+.6*ru3(8.,1)+.35*ru3(19.,0); n2=ru3(5.5,1)+.7*ru3(15,0)+.5*ru3(31.,1); st=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
c=(C/255)**2.2; pint=np.zeros((W,W),np.float32); hsv=cv2.cvtColor(C.astype(np.uint8),cv2.COLOR_BGR2HSV); pint[(abs(hsv[...,0].astype(int)-98)<9)&(hsv[...,1]>90)]=1; pint=cv2.GaussianBlur(pint,(0,0),1)[...,None]
l=c@np.array([.07,.72,.21]); nuevo=l[...,None]/l[pint[...,0]>.9].mean()*np.array([.150,.185,.135]); fade=.86+.12*n1[...,None]*.5; c=c*(1-pint)+nuevo*fade*pint # celeste electrico -> verde agua viejo, quemado por el sol
polvo=st(.35,.95,Q[...,1]+.12*n1)*st(.7,1.5,H[...,1])*.42; barro=st(.72,.22,H[...,1]+.10*n1)*.92; sal=st(1.0,1.9,n2+.55*st(.9,.3,H[...,1]))*st(1.1,.6,H[...,1])*.8; ox=st(1.35,1.75,n2+.25*n1)*pint[...,0]*.85
for m,col in ((polvo,[.11,.135,.16]),(np.maximum(barro,sal),[.052,.078,.112]),(ox,[.020,.055,.145])): c=c*(1-m[...,None])+np.array(col)*(.85+.15*n2[...,None]*.5)*m[...,None]
rou=np.clip(MR[...,1].astype(np.float32)/255,0,1); rou=np.maximum(rou,.38*pint[...,0]); rou=rou+(1-rou)*np.maximum.reduce([polvo*1.4,barro,sal,ox]).clip(0,1); met=MR[...,2]/255*(1-np.maximum.reduce([polvo,barro,sal,ox]).clip(0,1))*.75
cv2.imwrite(PUB+'/texturas/auto_c.jpg',(np.clip(c,0,1)**(1/2.2)*255).astype(np.uint8),[1,92]); cv2.imwrite(PUB+'/texturas/auto_n.jpg',N,[1,93]); cv2.imwrite(PUB+'/texturas/auto_m.jpg',np.dstack([met*255,rou.clip(0,1)*255,np.zeros((W,W))]).astype(np.uint8),[1,92])
def sale(nom,T):
    u,r_=np.unique(T,return_inverse=True); n=len(u); T=r_.reshape(-1,3); c=json.dumps({'n':n,'t':len(T),'huesos':[],'uv':1}).encode(); c+=b' '*((4-len(c)%4)%4); d=np.zeros((n,4),np.uint8); d[:,1]=255; q=U[u].copy(); q[:,1]=1-q[:,1]
    open(f'{PUB}/mallas/{nom}.bin','wb').write(np.uint32(len(c)).tobytes()+c+V[u].astype(np.float32).tobytes()+np.c_[(Nn[u]*127).round().astype(np.int8),np.zeros(n,np.int8)].tobytes()+d.tobytes()+q.astype(np.float32).tobytes()+T.astype(np.uint32).tobytes()); print(nom,n,len(T),V[u].min(0).round(2),V[u].max(0).round(2))
sale('auto',I[~vid]); sale('auto_v',I[vid]); v=V[I[vid]].mean(1); print('vidrios: z',np.histogram(v[:,2],8))
