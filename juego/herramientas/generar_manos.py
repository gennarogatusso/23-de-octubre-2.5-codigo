"""Mano real: malla base + piel fotografica de MakeHuman (CC0). Se posa con su esqueleto, se subdivide y se guarda recortada.
Uso: python3 generar_manos.py <carpeta_makehuman> <public>"""
import sys, json, math, numpy as np, cv2
from numba import njit, prange
MH,PUB=sys.argv[1],sys.argv[2]
V=[];T=[];F=[];FT=[];g=''
for l in open(f'{MH}/base.obj'):
    p=l.split()
    if not p: continue
    if p[0]=='v': V.append([float(a) for a in p[1:4]])
    elif p[0]=='vt': T.append([float(a) for a in p[1:3]])
    elif p[0]=='g': g=p[1]
    elif p[0]=='f' and g=='body': q=[a.split('/') for a in p[1:]]; F.append([int(a[0])-1 for a in q]); FT.append([int(a[1])-1 for a in q])
V=np.array(V);T=np.array(T); z=np.load(f'{MH}/makehuman-1.3.2/makehuman/data/targets.npz')
def objetivo(n,k):
    i=z[f'targets/{n}.index']; v=z[f'targets/{n}.vector'].astype(float)*1e-3; V[i]+=v*k
objetivo('macrodetails/caucasian-male-young',1); objetivo('macrodetails/universal-male-young-averagemuscle-averageweight',.7); objetivo('macrodetails/universal-male-young-maxmuscle-averageweight',.3)
V*=.1; sk=json.load(open(f'{MH}/default.mhskel')); W=json.load(open(f'{MH}/default_weights.mhw'))['weights']; J=lambda n: V[sk['joints'][n]].mean(0)
S='.R'; B=['lowerarm02','wrist']+[f'metacarpal{i}' for i in (1,2,3,4)]+[f'finger{f}-{j}' for f in range(1,6) for j in (1,2,3)]
cab={b:J(sk['bones'][b+S]['head']) for b in B}; col={b:J(sk['bones'][b+S]['tail']) for b in B}; pad={b:sk['bones'][b+S]['parent'].replace(S,'') for b in B}
w=np.zeros((len(V),len(B)+1))
for b,q in W.items():
    if not b.endswith(S): continue
    k=B.index(b[:-2]) if b[:-2] in B else len(B)
    for i,a in q: w[i,k]+=a
mu=cab['wrist']; nud=[cab[f'finger{f}-1'] for f in (2,3,4,5)]; nz=lambda a:a/np.linalg.norm(a)
Y=nz(nud[1]-mu); lado=nz(nud[0]-nud[3]); Z=nz(np.cross(lado,Y)); X=np.cross(Y,Z)   # X hacia el pulgar, Z sale de la palma
tip=col['finger3-3']; M0=np.stack([X,Y,Z],0); L=lambda p:(p-mu)@M0.T
print('pulgar x',L(cab['finger1-3'])[0].round(3),'largo',np.linalg.norm(tip-mu).round(3),'curva natural z',L(tip)[2].round(3), {b:L(cab[b]).round(3).tolist() for b in ('finger2-1','finger3-1','finger5-1','finger1-1')})
P=L(V); C={b:L(cab[b]) for b in B}; K={b:L(col[b]) for b in B}
def rot(a,t): a=nz(np.array(a,float)); c,s=math.cos(t),math.sin(t); k=np.array([[0,-a[2],a[1]],[a[2],0,-a[0]],[-a[1],a[0],0]]); return np.eye(3)+s*k+(1-c)*k@k
def posar(ang,pul,abre):
    """ang: {dedo:(mcp,pip,dip)} grados; pul: lista de (eje,angulo) por falange del pulgar"""
    M={}; 
    for b in B:
        pr=M.get(pad[b],(np.eye(3),np.zeros(3))); R=np.eye(3); h=C[b]
        if b.startswith('finger') and b[6]!='1':
            f,j=int(b[6]),int(b[8]); d=nz(K[b]-C[b]); ax=nz(np.cross(d,[0,0,1.])); R=rot(ax,math.radians(ang[f][j-1]))
            if j==1: R=R@rot([0,0,1],math.radians(abre*(3.4-f)*-1))
        elif b.startswith('finger1'): 
            for ax,a in pul[int(b[8])-1]: R=rot(ax,math.radians(a))@R
        Rm=pr[0]@R; M[b]=(Rm,pr[0]@h+pr[1]-Rm@h)
    Q=np.zeros_like(P); s=w[:,:len(B)].sum(1)+w[:,-1]; 
    for k,b in enumerate(B): Q+=w[:,k:k+1]*(P@M[b][0].T+M[b][1])
    Q+=w[:,-1:]*P; Q/=np.maximum(s,1e-9)[:,None]; jo={b:(M[b][0]@C[b]+M[b][1]) for b in B}; jt={b:(M[b][0]@K[b]+M[b][1]) for b in B}; return Q,jo,jt
sel=[i for i,f in enumerate(F) if all(w[v,:].sum()>0 and P[v,1]>-.13 for v in f) and all(w[v,:len(B)].sum()>.02 for v in f)]
def catmull(Vp,Vt,A,f,ft):
    n=len(Vp); f=np.array(f);ft=np.array(ft); fc=Vp[f].mean(1); tc=Vt[ft].mean(1); ac=A[f].mean(1); E={}; ef=[]
    for i,q in enumerate(f):
        for k in range(4): a,b=q[k],q[(k+1)%4]; E.setdefault((min(a,b),max(a,b)),[]).append(i)
    ke=list(E); ie={e:n+len(f)+i for i,e in enumerate(ke)}; ev=np.zeros((len(ke),3)); ea=np.zeros(len(ke)); bor=set()
    for i,(a,b) in enumerate(ke):
        fs=E[(a,b)]; ea[i]=(A[a]+A[b])/2
        if len(fs)==2: ev[i]=(Vp[a]+Vp[b]+fc[fs[0]]+fc[fs[1]])/4
        else: ev[i]=(Vp[a]+Vp[b])/2; bor|={a,b}
    acf=np.zeros((n,3));cf=np.zeros(n);ace=np.zeros((n,3));ce=np.zeros(n)
    for i,q in enumerate(f):
        for v in q: acf[v]+=fc[i];cf[v]+=1
    for (a,b) in ke: m=(Vp[a]+Vp[b])/2; ace[a]+=m;ce[a]+=1;ace[b]+=m;ce[b]+=1
    N=Vp.copy(); u=cf>0; k=cf[u][:,None]; N[u]=(acf[u]/k+2*ace[u]/ce[u][:,None]+(k-3)*Vp[u])/k
    for v in bor: N[v]=Vp[v]
    NV=np.vstack([N,fc,ev]); NA=np.r_[A,ac,ea]; NT=list(Vt)+list(tc); et={}; nf=[];nft=[]; t0=len(Vt)
    def tm(a,b):
        k=(min(a,b),max(a,b))
        if k not in et: et[k]=len(NT); NT.append((Vt[a]+Vt[b])/2)
        return et[k]
    for i,q in enumerate(f):
        for k in range(4):
            a,b,d=q[k],q[(k+1)%4],q[(k-1)%4]; ta,tb,td=ft[i][k],ft[i][(k+1)%4],ft[i][(k-1)%4]
            nf.append([a,ie[(min(a,b),max(a,b))],n+i,ie[(min(a,d),max(a,d))]]); nft.append([ta,tm(ta,tb),t0+i,tm(ta,td)])
    return NV,np.array(NT),NA,nf,nft
@njit(parallel=True,cache=True)
def ocl(P,N,A,B_,C_,D,mx):
    o=np.zeros(len(P))
    for i in prange(len(P)):
        h=0;m=0
        for d in range(len(D)):
            v=D[d]; c=v[0]*N[i,0]+v[1]*N[i,1]+v[2]*N[i,2]
            if c<.05: continue
            m+=1; ox,oy,oz=P[i]+N[i]*.0012
            for t in range(len(A)):
                e1=B_[t]-A[t];e2=C_[t]-A[t]; px=v[1]*e2[2]-v[2]*e2[1];py=v[2]*e2[0]-v[0]*e2[2];pz=v[0]*e2[1]-v[1]*e2[0]; det=e1[0]*px+e1[1]*py+e1[2]*pz
                if abs(det)<1e-14: continue
                tx=ox-A[t,0];ty=oy-A[t,1];tz=oz-A[t,2]; u=(tx*px+ty*py+tz*pz)/det
                if u<0 or u>1: continue
                qx=ty*e1[2]-tz*e1[1];qy=tz*e1[0]-tx*e1[2];qz=tx*e1[1]-ty*e1[0]; w_=(v[0]*qx+v[1]*qy+v[2]*qz)/det
                if w_<0 or u+w_>1: continue
                s=(e2[0]*qx+e2[1]*qy+e2[2]*qz)/det
                if 0<s<mx: h+=1; break
        o[i]=1-h/max(m,1)
    return o
UV0=T[np.array([FT[i] for i in sel]).ravel()]; lo=UV0.min(0)-.004; hi=UV0.max(0)+.004; print('uv',lo.round(3),hi.round(3))
def normales(Vp,f):
    f=np.array(f); a=np.cross(Vp[f[:,2]]-Vp[f[:,0]],Vp[f[:,3]]-Vp[f[:,1]]); N=np.zeros_like(Vp); [np.add.at(N,f[:,k],a) for k in range(4)]; return N/np.maximum(np.linalg.norm(N,axis=1),1e-12)[:,None]
def exportar(nom,ang,pul,abre,agarre=None):
    Q,jo,jt=posar(ang,pul,abre); us=sorted({v for i in sel for v in F[i]}); r={v:k for k,v in enumerate(us)}; ut=sorted({t for i in sel for t in FT[i]}); rt={t:k for k,t in enumerate(ut)}; Vp=Q[us]; Vt=(T[ut]-lo)/(hi-lo); f=[[r[v] for v in F[i]] for i in sel]; ft=[[rt[t] for t in FT[i]] for i in sel]; A=np.ones(len(Vp))
    Vp,Vt,A,f,ft=catmull(Vp,Vt,A,f,ft); N=normales(Vp,f); fa=np.array(f); tr=np.vstack([fa[:,[0,1,2]],fa[:,[0,2,3]]]); g_=(1+5**.5)/2; k=np.arange(56); ph=np.arccos(1-2*(k+.5)/56); th=2*np.pi*k/g_; D=np.c_[np.sin(ph)*np.cos(th),np.sin(ph)*np.sin(th),np.cos(ph)]; A=ocl(Vp,N,Vp[tr[:,0]],Vp[tr[:,1]],Vp[tr[:,2]],D,.05)
    Vp,Vt,A,f,ft=catmull(Vp,Vt,A,f,ft); N=normales(Vp,f); par={}; ov=[];of=[]
    for q,qt in zip(f,ft):
        t=[]
        for a,b in zip(q,qt):
            if (a,b) not in par: par[(a,b)]=len(ov); ov.append((a,b))
            t.append(par[(a,b)])
        of+=[[t[0],t[1],t[2]],[t[0],t[2],t[3]]]
    ov=np.array(ov); I=np.array(of,np.uint32); v=Vp[ov[:,0]].astype(np.float32); n=N[ov[:,0]]
    if (np.cross(v[I[:,1]]-v[I[:,0]],v[I[:,2]]-v[I[:,0]])*n[I[:,0]]).sum()<0: I=I[:,::-1]
    m=np.array([jo['finger3-1'],jo['finger3-2'],jo['finger3-3'],jt['finger3-3'],jo['finger2-2'],jt['finger2-3'],jo['finger4-2'],jt['finger4-3']]).mean(0)
    m=m if agarre is None else np.array(agarre); c=json.dumps({'n':len(v),'t':len(I),'huesos':[],'uv':1,'agarre':m.round(4).tolist()}).encode(); c+=b' '*((4-len(c)%4)%4)
    dat=np.c_[np.zeros(len(v)),A[ov[:,0]]*255,np.zeros((len(v),2))].astype(np.uint8)
    open(f'{PUB}/mallas/{nom}.bin','wb').write(np.uint32(len(c)).tobytes()+c+v.tobytes()+np.c_[(n*127).astype(np.int8),np.zeros(len(v),np.int8)].tobytes()+dat.tobytes()+Vt[ov[:,1]].astype(np.float32).tobytes()+np.ascontiguousarray(I).tobytes()); print(nom,len(v),len(I),'agarre',m.round(3),v.min(0).round(3),v.max(0).round(3))
# puño alrededor de un cilindro de 17 mm de radio cuyo eje cruza la palma a 30 grados, con el pulgar arriba (la linterna)
exportar('mano_linterna',{2:(37.7,49.8,25.6),3:(46.1,60.9,31.3),4:(45.3,58.9,30.2),5:(44.2,54.2,30.0)},[[([0, 1, 0],-40),([0, 0, 1],0)],[([0, 0, 1],-10)],[([0, 0, 1],0)]],1.0,(0.0040,0.0720,0.0401))
exportar('mano_celu',{2:(0,50,60),3:(0,85,50),4:(10,75,50),5:(20,60,30)},[[([0,1,0],16),([0,0,1],-30)],[([0,0,1],10)],[([0,0,1],18)]],3.0)
# piel: recorte ampliado + poros, normal desde la foto
im=cv2.imread(f'{MH}/ara/package/assets/textures/skin_young_caucasian_male.jpg'); H,Wd=im.shape[:2]; x0,x1=int(lo[0]*Wd),int(np.ceil(hi[0]*Wd)); y0,y1=int((1-hi[1])*H),int(np.ceil((1-lo[1])*H)); c=im[y0:y1,x0:x1]; print('recorte',c.shape); N=1024
c=cv2.resize(c,(N,N),interpolation=cv2.INTER_LANCZOS4).astype(np.float32)/255; c=cv2.bilateralFilter(c,7,.05,3); rng=np.random.default_rng(3); q=cv2.GaussianBlur(rng.standard_normal((N,N)).astype(np.float32),(0,0),1.1); q2=cv2.GaussianBlur(rng.standard_normal((N,N)).astype(np.float32),(0,0),3.2); lum=cv2.cvtColor(c,cv2.COLOR_BGR2GRAY); det=lum-cv2.GaussianBlur(lum,(0,0),9)
h=det*2.2+q*.022+q2*.05; c=np.clip(c*(1+(q*.05+q2*.10+det*.7)[...,None]),0,1); cv2.imwrite(f'{PUB}/texturas/mano_c.jpg',(c*255).astype(np.uint8),[1,92]); gx=(np.roll(h,-1,1)-np.roll(h,1,1))*5; gy=(np.roll(h,-1,0)-np.roll(h,1,0))*5; n=1/np.sqrt(gx*gx+gy*gy+1)
r=np.clip(.52+.25*(1-lum)+q*.08,.3,.9); cv2.imwrite(f'{PUB}/texturas/mano_n.jpg',(np.dstack([r,gy*n*.5+.5,-gx*n*.5+.5])*255).clip(0,255).astype(np.uint8),[1,92])

# ---------- ropa: camisa, jean y zapatillas (MakeHuman CC0), con peso de huesos ----------
import gzip, struct
AS=f'{MH}/ara/package/assets/'
def pack(n):
    d=gzip.decompress(open(AS+f'proxies/{n}.pack','rb').read()); L=struct.unpack('<I',d[4:8])[0]; j=json.loads(d[8:8+L]); o=8+L; o+=(4-o%4)%4; R={}
    for a in j['arrays']: R[a['name']]=np.frombuffer(d,{'Uint32Array':np.uint32,'Float32Array':np.float32,'Uint16Array':np.uint16,'Int32Array':np.int32,'Uint8Array':np.uint8,'Int16Array':np.int16,'Int8Array':np.int8}[a['type']],a['length'],o+a['offset'])
    return j['meta'],R
def ropa(n):
    m,R=pack(n); print(n,{k:v.shape for k,v in R.items()}); r=R['refs'].reshape(-1,3); q=R['weights'].reshape(-1,3); of=R['offsets'].reshape(-1,3); sc=[]
    for k,(a,b,d) in enumerate(m['scale']): sc.append(abs(V[a][k]-V[b][k])/ (d*.1))
    v=(V[r]*q[...,None]).sum(1)+of*np.array(sc)*.1; return m,R,r,q,v
def malla_ropa(R):
    f=np.asarray(next(R[k] for k in ('indices','index','faces','tris','triangles') if k in R)).astype(int); u=next(R[k] for k in ('uvs','uv','texcoords') if k in R).reshape(-1,2); return f,u,R
def nsuave(v,I,mapa=None):
    a=np.cross(v[I[:,1]]-v[I[:,0]],v[I[:,2]]-v[I[:,0]]); N=np.zeros_like(v); [np.add.at(N,I[:,k],a) for k in range(3)]
    _,inv=np.unique(np.round(v,6),axis=0,return_inverse=True); inv=inv.ravel(); G=np.zeros((inv.max()+1,3)); np.add.at(G,inv,N); N=G[inv]; return N/np.maximum(np.linalg.norm(N,axis=1),1e-12)[:,None]
def guardar(nom,v,n,u,I,ao=None,hu=None,wi=None,ww=None,extra={}):
    c=json.dumps({'n':len(v),'t':len(I),'huesos':hu or [],'uv':1,**extra}).encode(); c+=b' '*((4-len(c)%4)%4); ao=np.ones(len(v)) if ao is None else ao
    b=np.uint32(len(c)).tobytes()+c+v.astype(np.float32).tobytes()+np.c_[(n*127).astype(np.int8),np.zeros(len(v),np.int8)].tobytes()+np.c_[np.zeros(len(v)),ao*255,np.zeros((len(v),2))].astype(np.uint8).tobytes()
    if hu: b+=wi.astype(np.uint8).tobytes()+ww.astype(np.uint8).tobytes()
    open(f'{PUB}/mallas/{nom}.bin','wb').write(b+u.astype(np.float32).tobytes()+np.ascontiguousarray(I.astype(np.uint32)).tobytes()); print(nom,len(v),len(I),v.min(0).round(2),v.max(0).round(2))
WA={}  # peso de cada vertice base por hueso crudo
for b,q in W.items():
    for i,a in q: WA.setdefault(i,{})[b]=a
def pesos(r,q,grupos):
    o=np.zeros((len(r),len(grupos)))
    for i in range(len(r)):
        for k in range(3):
            for b,a in WA.get(int(r[i,k]),{}).items():
                g=next((h for h,f in enumerate(grupos) if f(b)),0); o[i,g]+=a*q[i,k]
    return o/np.maximum(o.sum(1),1e-9)[:,None]

def esquinas(R,r,q,v):
    fv,fu,sz=R['faceVerts'].astype(int),R['faceUVs'].astype(int),R['faceSizes'].astype(int); D={}; T_=[]; o=0
    for k in sz:
        c=[]
        for a,b in zip(fv[o:o+k],fu[o:o+k]):
            if (a,b) not in D: D[(a,b)]=len(D)
            c.append(D[(a,b)])
        for t in range(1,k-1): T_.append([c[0],c[t],c[t+1]])
        o+=k
    K=np.array(list(D)); return np.array(T_),R['uvs'].reshape(-1,2)[K[:,1]],r[K[:,0]],q[K[:,0]],v[K[:,0]]
def exp_cuerpo():
    G=[lambda b: not any(k in b for k in ('leg','foot','toe','spine03','spine02','spine01','neck','head','clav','should','arm','breast','wrist','finger','metac')), lambda b: any(k in b for k in ('spine03','spine02','spine01','neck','head','clav','should','breast','upperarm'))]
    for s in ('.L','.R'): G+= [lambda b,s=s: 'upperleg' in b and b.endswith(s), lambda b,s=s: 'lowerleg' in b and b.endswith(s), lambda b,s=s: ('foot' in b or 'toe' in b) and b.endswith(s)]
    hd=lambda n: V[sk['joints'][sk['bones'][n]['head']]].mean(0); py=V[:13380,1].min(); piso=np.array([0,py,0]); ej=[hd('spine05') if 'spine05' in sk['bones'] else hd('root'),hd('spine03')]+[hd(b+s) for s in ('.L','.R') for b in ('upperleg01','lowerleg01','foot')]; nom=['pelvis','torso','musloL','piernaL','pieL','musloR','piernaR','pieR']; par=[-1,0,0,2,3,0,5,6]; H=1.80/(V[:13380,1].max()-py); hu=[{'n':n,'p':p,'pos':((e-piso)*H).round(4).tolist()} for n,p,e in zip(nom,par,ej)]; print('alto base',1/H*1.8, {h['n']:h['pos'] for h in hu})
    for nm,f in (('cuerpo','outfit_male_casualsuit03'),('zapas','shoes_shoes02')):
        m,R,r,q,v=ropa(f); I,u,r,q,v=esquinas(R,r,q,v)
        P_=pesos(r,q,G); arm=np.zeros(len(r))
        for i in range(len(r)):
            for k in range(3): arm[i]+=q[i,k]*sum(a for b,a in WA.get(int(r[i,k]),{}).items() if any(z_ in b for z_ in ('lowerarm','wrist','finger','upperarm02')))
        if nm=='cuerpo': I=I[(arm[I]<.35).all(1)]
        v2=(v-piso)*H; n=nsuave(v2,I); ix=np.argsort(-P_,1)[:,:4]; ww=np.take_along_axis(P_,ix,1); ww/=ww.sum(1)[:,None]; wi=np.round(ww*255).astype(int); wi[:,0]+=255-wi.sum(1); us=np.unique(I); mp=np.full(len(v2),-1); mp[us]=np.arange(len(us)); guardar(nm,v2[us],n[us],u[us],mp[I],hu=hu,wi=ix[us],ww=wi[us])
def exp_manga():  # manga de camisa con puño y pliegues, en el marco de la mano
    nt,na=90,64; vs=[];us_=[]; rng=np.random.default_rng(5); fa=rng.random((9,3))*6.28
    for i in range(nt+1):
        t=i/nt; y=-.026-t*.33; rx=np.interp(t,[0,.25,1],[.0305,.040,.058]); rz=np.interp(t,[0,.25,1],[.0235,.034,.052]); pun=1-np.clip((t-.10)/.02,0,1)
        for k in range(na+1):
            an=k/na*2*math.pi; f=sum(math.sin(an*(1+j%4)+fa[j,0]+t*(9+j*5))*math.sin(t*(13+j*6)+fa[j,1])/(1.5+j*.35) for j in range(9)); arr=max(0,1-abs(t-.17)/.09)*.0020*math.sin(t*120+2*math.sin(an+1)); e=.0075+.0028*pun+(1-pun)*(.0024*f+arr+.004*min(1,(t-.1)*6 if t>.1 else 0))
            if i==0: e-=.0055
            c,q=math.cos(an),math.sin(an); vs.append([c*(rx+e),y,q*(rz+e)+.002+t*.012]); us_.append([.345+.072*abs(((k/na*2)%2)-1),1-(.625+.26*t)])
    v=np.array(vs); I=[]; w_=na+1
    for i in range(nt):
        for k in range(na): a=i*w_+k; I+=[[a,a+1,a+w_],[a+1,a+w_+1,a+w_]]
    I=np.array(I); n=nsuave(v,I); 
    if (n*(v-np.c_[v[:,0]*0,v[:,1],v[:,0]*0])).sum()<0: n=-n; I=I[:,::-1]
    guardar('manga',v,n,np.array(us_),I)
import shutil
exp_cuerpo(); exp_manga(); A_=AS+'textures/'
for a,b in (('outfit_male_casualsuit03','ropa'),('outfit_shoes02','zapas')):
    im=cv2.imread(A_+a+'.jpg').astype(np.float32)/255; nf=cv2.imread(A_+a+'_normal.jpg'); im=im**1.15*np.array([.80,.86,.90],np.float32) if b=='ropa' else im; cv2.imwrite(f'{PUB}/texturas/{b}_c.jpg',(im*255).clip(0,255).astype(np.uint8),[1,90]); H=im.shape[0]
    if nf is None: l=cv2.GaussianBlur(cv2.cvtColor(im,cv2.COLOR_BGR2GRAY),(0,0),1); gx=(np.roll(l,-1,1)-np.roll(l,1,1))*3; gy=(np.roll(l,-1,0)-np.roll(l,1,0))*3; k=1/np.sqrt(gx*gx+gy*gy+1); nf=(np.dstack([l*0+1,gy*k*.5+.5,-gx*k*.5+.5])*255)
    nf=cv2.resize(nf.astype(np.float32),(H,H)); nf[...,0]=205 if b=='ropa' else 140; cv2.imwrite(f'{PUB}/texturas/{b}_n.jpg',nf.clip(0,255).astype(np.uint8),[1,90])
