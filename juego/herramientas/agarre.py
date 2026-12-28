"""Cierra la mano sobre la linterna: cada falange se dobla hasta apoyar en el cilindro sin atravesarlo. Agarre en diagonal, palma abajo de la linterna y pulgar cruzado por arriba.
Uso: python3 agarre.py <carpeta_makehuman> <public>  (usa las funciones de generar_manos.py)"""
import sys, os; src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'generar_manos.py')).read().split('# puño alrededor')[0]; exec(compile(src,os.path.join(os.path.dirname(os.path.abspath(__file__)),'generar_manos.py'),'exec'))
from scipy.optimize import minimize
from scipy.spatial import cKDTree
RAD=.0168; FI=math.radians(float(os.environ.get('FI','38'))); UD=math.radians(float(os.environ.get('UD','22'))); EX=math.radians(float(os.environ.get('EX','-28'))); PASA=np.array([float(os.environ.get('PX','.0')),float(os.environ.get('PY','.068')),0])
u=np.array([math.cos(FI),math.sin(FI),0.]); dom=w.argmax(1); en=lambda *n:[i for i in range(len(P)) if w[i].sum()>0 and dom[i]<len(B) and B[dom[i]] in n]
base_a={2:[20,30,15],3:[25,40,20],4:[30,45,25],5:[35,45,25]}; pul0=[[([0,1,0],0),([0,0,1],0)],[([0,0,1],0)],[([0,0,1],0)]]
def d_(q,c): z_=q-c; return np.linalg.norm(z_-(z_@u)[:,None]*u,axis=1)-RAD
Q0,_,_=posar(base_a,pul0,1.); palma=en('metacarpal1','metacarpal2','metacarpal3','metacarpal4','wrist')
a,b_=.005,.08
for _ in range(40):
    m=(a+b_)/2; c=PASA+[0,0,m]; dm=np.sort(d_(Q0[palma],c))[8]
    if dm<-.0012: a=m
    else: b_=m
C0=PASA+[0,0,b_]; print('centro',C0.round(4),'palma min',d_(Q0[palma],C0).min().round(4))
fal={(f,j):en(f'finger{f}-{j}') for f in range(1,6) for j in (1,2,3)}; ang={}
sep={}
def pose1(f,x):
    A_=dict(base_a); A_[f]=list(x[:3]); return A_
def posar1(f,x): # solo un dedo, con su apertura
    M={}; h=C[f'finger{f}-1']; pr=(np.eye(3),np.zeros(3)); out={}
    for j in (1,2,3):
        b=f'finger{f}-{j}'; d=nz(K[b]-C[b]); ax=nz(np.cross(d,[0,0,1.])); R=rot(ax,math.radians(x[j-1]))
        if j==1: R=rot([0,0,1],math.radians(x[3]))@R
        Rm=pr[0]@R; pr=(Rm,pr[0]@C[b]+pr[1]-Rm@C[b]); M[b]=pr
    return M
def mueve(ix,M):
    q=np.zeros((len(ix),3)); W_=w[ix]; s=W_.sum(1)
    for k,b in enumerate(B): 
        R,t=M.get(b,(np.eye(3),np.zeros(3))); q+=W_[:,k:k+1]*(P[ix]@R.T+t)
    q+=W_[:,-1:]*P[ix]; return q/s[:,None]
prev=None
for f in (2,3,4,5):
    I=fal[(f,1)]+fal[(f,2)]+fal[(f,3)]; n1=len(fal[(f,1)]); n2=n1+len(fal[(f,2)]); ab0={2:4,3:0,4:-4,5:-9}[f]
    def costo(x):
        q=mueve(I,posar1(f,x)); d=d_(q,C0); c=0
        for a_,b2,pe in ((0,n1,.12 if f>3 else .3),(n1,n2,1.),(n2,len(I),1.3)): dd=np.sort(d[a_:b2]); c+=pe*((dd[:6].mean()+.0006)*1e3)**2
        c+=.02*(np.minimum(d+.0018,0)**2).sum()*1e6*4
        c+=.0009*((x[2]-.62*x[1])**2)+.03*(x[3]-ab0)**2+sum(max(0,lo_-v)**2+max(0,v-hi_)**2 for v,lo_,hi_ in zip(x[:3],(5,20,8),(88,100,62)))*.6
        if prev is not None: # no se meten un dedo en otro
            from scipy.spatial import cKDTree; dd,_=prev.query(q,k=1); c+=(np.minimum(dd-.0016,0)**2).sum()*1e6*.35
        return c
    best=None
    for x0 in ([15,35,20,ab0],[35,45,25,ab0],[55,55,30,ab0],[25,70,35,ab0]):
        r_=minimize(costo,x0,method='Nelder-Mead',options={'maxiter':500,'xatol':.05,'fatol':1e-3}); 
        if best is None or r_.fun<best.fun: best=r_
    ang[f]=best.x; q=mueve(I,posar1(f,best.x)); d=d_(q,C0); print('dedo',f,best.x.round(1),'costo',round(best.fun,2),'contacto mm',[round(np.sort(d[a_:b2])[:6].mean()*1e3,1) for a_,b2 in ((0,n1),(n1,n2),(n2,len(I)))],'hunde',round(d.min()*1e3,1)); from scipy.spatial import cKDTree; prev=cKDTree(q)
# pulgar: base con dos giros, y dos falanges. Va por el otro lado y termina cruzado arriba
It=fal[(1,1)]+fal[(1,2)]+fal[(1,3)]; t1=len(fal[(1,1)]); t2=t1+len(fal[(1,2)]); pal=np.array([0,0,1.]); arr=nz(pal-(pal@u)*u); v=np.cross(u,arr) # arr: del eje hacia afuera de la palma
otros=cKDTree(np.vstack([mueve(fal[(f,1)]+fal[(f,2)]+fal[(f,3)],posar1(f,ang[f])) for f in (2,3)]))
TI=float(os.environ.get('TI','42')); AV=float(os.environ.get('AV','.030'))
def pulgar(x):
    M={}; pr=(np.eye(3),np.zeros(3))
    for j in (1,2,3):
        b=f'finger1-{j}'; dt=nz(K[b]-C[b]); fl=nz(np.cross(dt,nz(np.array([.25,.1,1.])))) 
        R=rot([0,1,0],math.radians(x[0]))@rot([0,0,1],math.radians(x[1]))@rot(dt,math.radians(x[2])) if j==1 else rot(fl,math.radians(x[1+j])); Rm=pr[0]@R; pr=(Rm,pr[0]@C[b]+pr[1]-Rm@C[b]); M[b]=pr
    return M
def ct(x):
    M=pulgar(x); q=mueve(It,M); d=d_(q,C0); R,t=M['finger1-3']; tip_=R@K['finger1-3']+t-C0; ax=tip_@u; rd=tip_-ax*u; an=math.degrees(math.atan2(rd@v,rd@arr)); c=0 # an: 0 = punta justo opuesta a la palma
    for a_,b2,pe in ((t1,t2,.5),(t2,len(It),1.4)): c+=pe*((np.sort(d[a_:b2])[:6].mean()+.0005)*1e3)**2
    c+=(np.minimum(d+.0016,0)**2).sum()*1e6*.09+.006*(an-TI)**2+((ax-AV)*1e3)**2*.012+.0018*(x[0]**2+x[1]**2)+.004*x[2]**2+.004*((x[3]-15)**2+(x[4]-15)**2)*.5+sum(max(0,-10-z_)**2+max(0,z_-60)**2 for z_ in x[3:])*.05
    dd,_=otros.query(q,k=1); return c+(np.minimum(dd-.0025,0)**2).sum()*1e6*.3
best=None
for x0 in ([-40,0,0,10,10],[-20,-20,0,20,20],[20,20,0,20,20],[40,-20,0,10,20],[-60,20,20,0,10],[0,-40,-20,20,20],[60,0,0,10,10]):
    r_=minimize(ct,x0,method='Nelder-Mead',options={'maxiter':2500,'xatol':.05,'fatol':1e-3})
    if best is None or r_.fun<best.fun: best=r_
q=mueve(It,pulgar(best.x)); d=d_(q,C0); M=pulgar(best.x); R,t=M['finger1-3']; tp=R@K['finger1-3']+t-C0; print('pulgar',best.x.round(1),'costo',round(best.fun,2),'contacto',[round(np.sort(d[a_:b2])[:6].mean()*1e3,1) for a_,b2 in ((0,t1),(t1,t2),(t2,len(It)))],'hunde',round(d.min()*1e3,1),'punta: angulo',round(math.degrees(math.atan2((tp-(tp@u)*u)@v,(tp-(tp@u)*u)@arr))),'avance mm',round(tp@u*1e3))
MF={}; [MF.update(posar1(f,ang[f])) for f in ang]; MF.update(M)
RA=rot([0,0,1],UD*float(os.environ.get('SU','1')))@rot([1,0,0],EX*float(os.environ.get('SE','1'))); RA=(rot([1,0,0],EX*float(os.environ.get('SE','1')))@rot([0,0,1],UD*float(os.environ.get('SU','1')))).T
rv=np.array([RA[2,1]-RA[1,2],RA[0,2]-RA[2,0],RA[1,0]-RA[0,1]]); th=math.acos((np.trace(RA)-1)/2); rv=nz(rv)
def posar(ang_,pul_,abre_): # reemplaza a la de generar_manos: dedos del ajuste y muñeca doblada con los pesos reales
    ix=np.arange(len(P)); s=w.sum(1); Q=np.where(s[:,None]>0,mueve_seg(ix,MF),P); fa=np.zeros(len(P)); g=s>0; fa[g]=(w[g,B.index('lowerarm02')]+w[g,-1])/s[g]; fa=np.where((P[:,1]<-.012)|(fa>0),np.maximum(fa,np.clip((-.004-P[:,1])/.05,0,1)),0); fa=fa*fa*(3-2*fa); cc,ss=np.cos(fa*th),np.sin(fa*th); Q=Q*cc[:,None]+np.cross(np.broadcast_to(rv,Q.shape),Q)*ss[:,None]+rv*((Q@rv)*(1-cc))[:,None]
    jo={b:(MF[b][0]@C[b]+MF[b][1]) if b in MF else C[b] for b in B}; jt={b:(MF[b][0]@K[b]+MF[b][1]) if b in MF else K[b] for b in B}; return Q,jo,jt
def mueve_seg(ix,M):
    q=np.zeros((len(ix),3)); W_=w[ix]; s=np.maximum(W_.sum(1),1e-9)
    for k,b in enumerate(B): R,t=M.get(b,(np.eye(3),np.zeros(3))); q+=W_[:,k:k+1]*(P[ix]@R.T+t)
    q+=W_[:,-1:]*P[ix]; return q/s[:,None]
nom=os.environ.get('NOM','mano_linterna'); exportar(nom,None,None,0,tuple(C0))
p=f'{PUB}/mallas/{nom}.bin'; b=open(p,'rb').read(); n=int(np.frombuffer(b[:4],np.uint32)[0]); j=json.loads(b[4:4+n]); j['eje']=u.round(5).tolist(); j['brazo']=RA.round(5).ravel().tolist(); c=json.dumps(j).encode(); c+=b' '*((4-len(c)%4)%4); open(p,'wb').write(np.uint32(len(c)).tobytes()+c+b[4+n:]); print('codo hacia',(RA@[0,-1,0]).round(2))
