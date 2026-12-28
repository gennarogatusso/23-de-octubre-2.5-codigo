"""Hongos modelados uno por uno: sombrero con borde irregular, laminillas de verdad, pie con fibras, morillas con sus alveolos, orejas de palo y hongos finitos en racimo.
Uso: hongos.py <public>. Salen hongo_0..5.bin y una textura comun (hongos_c/_n) de 4x2 celdas"""
import sys,json,math,numpy as np,cv2; from scipy.ndimage import gaussian_filter,map_coordinates
PUB=sys.argv[1]; rng=np.random.default_rng(11); CE=512; NX,NY=4,2
def ruido(h,w,ry,rx,oct=5,per=True): # ruido que se repite en x
    o=np.zeros((h,w)); a=1.
    for k in range(oct): g=rng.standard_normal((max(2,int(ry*2**k)),max(2,int(rx*2**k)))); g=np.pad(g,((2,2),(2,2)),'wrap' if per else 'reflect'); y=np.linspace(2,g.shape[0]-3,h); x=np.linspace(2,g.shape[1]-2,w,endpoint=False); o+=a*map_coordinates(g,np.meshgrid(y,x,indexing='ij'),order=3,mode='nearest'); a*=.5
    return o/o.std()
S=lambda a,b,x: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); L3=lambda c: np.array(c,float)[None,None]
def celda(tipo): # u = vuelta, v = del centro al borde (sombrero) o de abajo arriba (pie). Devuelve color lineal y alturas
    h=w=CE; v,u=np.meshgrid(np.linspace(0,1,h),np.linspace(0,1,w,endpoint=False),indexing='ij'); n1=ruido(h,w,3,4); n2=ruido(h,w,12,14); fib=ruido(h,w,3,90,3); f2=ruido(h,w,2,34,3); n3=ruido(h,w,40,46,3)
    if tipo=='pardo': c=L3([.20,.095,.040])*(1-S(.1,.95,v)[...,None])+L3([.36,.21,.095])*S(.1,.95,v)[...,None]; c=c*(1+.16*n1+.10*fib+.06*n3)[...,None]; z=.5*fib+.4*n3+.3*n2; q=S(.93,1,v)[...,None]; c=c*(1-q)+L3([.44,.33,.20])*q
    elif tipo=='rojo': c=L3([.42,.030,.016])*(1-S(.55,1,v)[...,None])+L3([.52,.12,.030])*S(.55,1,v)[...,None]; c=c*(1+.12*n1+.05*fib)[...,None]; z=.15*fib+.1*n3
    elif tipo=='morilla': c=L3([.26,.165,.075])*(1+.20*n1+.12*n2+.08*n3)[...,None]; z=.5*n3+.4*n2
    elif tipo=='repisa': b=np.sin(v*46+n1*1.1+.9*n2)*.5+.5; c=L3([.13,.075,.042])*(1-b[...,None])+L3([.31,.20,.115])*b[...,None]; q=S(.90,.985,v+.012*n2)[...,None]; c=c*(1-q)+L3([.62,.55,.42])*q; c=c*(1+.12*n2+.08*fib)[...,None]; z=b*1.2+.5*n3+.3*fib
    elif tipo=='lamina': c=L3([.40,.27,.155])*(1+.12*n1+.10*f2)[...,None]; c*=(1-.45*S(.75,1.,v))[...,None]; z=.5*f2
    elif tipo=='pie': c=L3([.52,.43,.31])*(1+.13*fib+.12*n1+.05*n3)[...,None]; q=(1-S(.02,.30,v+.05*n2))[...,None]; c=c*(1-q)+L3([.13,.090,.052])*q; z=1.0*fib+.4*n2
    elif tipo=='fino': c=L3([.34,.27,.19])*(1-S(.0,.55,v)[...,None]*.0); es=np.sin(u*2*np.pi*34)*S(.35,.95,v); c=c*(1.05-.35*(1-S(0,.35,v))+.17*es+.08*n1)[...,None]; z=es*.8+.2*n3
    elif tipo=='berruga': c=L3([.66,.60,.47])*(1+.10*n2+.08*n3)[...,None]; z=.6*n3+.6*n2
    g=1-np.clip(.25*S(.8,2.4,n2*n1)[...,None],0,.35); return c*g,z
CEL=['pardo','rojo','morilla','repisa','lamina','pie','fino','berruga']; A=np.zeros((CE*NY,CE*NX,3)); Nn=np.zeros((CE*NY,CE*NX,3),np.uint8); RUG=dict(pardo=.55,rojo=.30,morilla=.80,repisa=.72,lamina=.80,pie=.78,fino=.42,berruga=.85)
for i,t in enumerate(CEL):
    c,z=celda(t); y,x=(i//NX)*CE,(i%NX)*CE; A[y:y+CE,x:x+CE]=c; z=gaussian_filter(z,.7,mode=('nearest','wrap')); gx=(np.roll(z,-1,1)-np.roll(z,1,1))*.42; gy=np.gradient(z,axis=0)*.84; m=np.sqrt(gx**2+gy**2+1); Nn[y:y+CE,x:x+CE]=np.dstack([np.full((CE,CE),RUG[t]*255),(gy/m*.5+.5)*255,(-gx/m*.5+.5)*255]).clip(0,255)
sr=lambda c: np.where(c<.0031308,c*12.92,1.055*np.clip(c,0,1)**(1/2.4)-.055); cv2.imwrite(PUB+'/texturas/hongos_c.jpg',(sr(np.clip(A,0,1))[...,::-1]*255).astype(np.uint8),[1,93]); cv2.imwrite(PUB+'/texturas/hongos_n.jpg',Nn,[1,93])
def uv(t,u,v): i=CEL.index(t); m=.012; return np.stack([(i%NX+m+np.clip(u,0,1)*(1-2*m))/NX,1-(i//NX+m+np.clip(v,0,1)*(1-2*m))/NY],-1)
class Mo:
    def __init__(s): s.V=[];s.N=[];s.U=[];s.I=[];s.A=[];s.n=0
    def red(s,P,U,ao=1.,cierra=True): # P: filas x columnas x 3
        h,w=P.shape[:2]; I=[]
        for j in range(h-1):
            for i in range(w-1): a=j*w+i; I+=[[a,a+1,a+w],[a+1,a+w+1,a+w]]
        I=np.array(I); V=P.reshape(-1,3); f=np.cross(V[I[:,1]]-V[I[:,0]],V[I[:,2]]-V[I[:,0]]); N=np.zeros_like(V); 
        for k in range(3): np.add.at(N,I[:,k],f)
        N=N.reshape(h,w,3)
        if cierra: q=N[:,0]+N[:,-1]; N[:,0]=N[:,-1]=q
        for j in (0,h-1):
            if np.ptp(P[j],axis=0).max()<1e-6: N[j]=N[j].sum(0)
        N=N.reshape(-1,3); N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12; s.V.append(V);s.N.append(N);s.U.append(U.reshape(-1,2));s.I.append(I+s.n);s.A.append(np.broadcast_to(ao,(h,w)).reshape(-1)); s.n+=len(V)
    def junta(s,o,M=np.eye(3),t=(0,0,0)): V=np.vstack(o.V)@M.T+t; NI=np.linalg.inv(M); N=np.vstack(o.N)@NI; N/=np.linalg.norm(N,axis=1,keepdims=True); s.V.append(V);s.N.append(N);s.U.append(np.vstack(o.U));s.I.append(np.vstack(o.I)+s.n);s.A.append(np.concatenate(o.A));s.n+=len(V)
    def guarda(s,nom):
        V=np.vstack(s.V);N=np.vstack(s.N);U=np.vstack(s.U);I=np.vstack(s.I);A=np.concatenate(s.A); n=len(V); c=json.dumps({'n':n,'t':len(I),'huesos':[],'uv':1}).encode(); c+=b' '*((4-len(c)%4)%4); d=np.zeros((n,4),np.uint8); d[:,1]=255*np.clip(A,0,1); open(f'{PUB}/mallas/{nom}.bin','wb').write(np.uint32(len(c)).tobytes()+c+V.astype(np.float32).tobytes()+np.c_[(N*127).round().astype(np.int8),np.zeros(n,np.int8)].tobytes()+d.tobytes()+U.astype(np.float32).tobytes()+I.astype(np.uint32).tobytes()); print(nom,n,len(I),np.ptp(V,axis=0).round(3))
def onda(a,k=4): 
    o=np.zeros_like(a)
    for i in range(1,k+1): o+=rng.normal()/i*np.sin(i*a+rng.uniform(0,6.28))
    return o
def seta(H,R,tipo='pardo',cupula=.62,borde=.10,seg=40,lam=44,pie=.16,verr=0,anillo=False,bulbo=.25,rev=0.): # H alto, R radio del sombrero
    m=Mo(); a=np.linspace(0,2*np.pi,seg+1); on=onda(a,5); on[-1]=on[0]; on2=onda(a,7); on2[-1]=on2[0]; t=np.linspace(0,1,15)[:,None]; r=np.sin(t*np.pi/2)**.92; rr=R*r*(1+.055*on*t**2); alt=R*cupula*(np.sqrt(np.clip(1-(r*.985)**2,0,1))**(1+rev)); y=H+alt-R*cupula*.0+on2*R*.025*t**2+.02*R*on*(1-t)
    U=uv(tipo,np.broadcast_to(np.linspace(0,1,seg+1),(15,seg+1)),np.broadcast_to(t,(15,seg+1))); P=np.stack([rr*np.cos(a),np.broadcast_to(y,rr.shape),-rr*np.sin(a)],-1); m.red(P,U); B=P[-1]
    # borde doblado y cara de abajo con laminillas: dientes finos en vuelta
    sl=lam*2; al=np.linspace(0,2*np.pi,sl*1+1); f=lambda q: np.stack([np.interp(al,a,q[:,k]) for k in range(3)],-1); b0=f(B); cen=np.array([0,H+R*cupula*.18,0]); F=[]; ks=[0.,.04,.10,.35,.62,.84]; di=(np.arange(sl+1)%2)
    for k in ks: q=b0*(1-k)+cen*k; q[:,1]=b0[:,1]*(1-k**.8)+(H+R*cupula*.30)*k**.8 if k>.05 else b0[:,1]-R*borde*(k/.04); d=R*min(.17,cupula*.26)*S(.05,.12,k)*(1-.55*k); q[:,1]+=d*di; F.append(q)
    F=np.array(F)[:,::-1]; vv=np.array(ks)[:,None]*np.ones(sl+1); ao=np.where(np.array(ks)[:,None]>.05,.95-.60*(di[::-1][None]),1.)*(1-.35*np.array(ks)[:,None]); m.red(F,uv('lamina',np.broadcast_to(np.linspace(0,1,sl+1)*.999,vv.shape),vv),ao,False)
    # pie
    n=11; ts=np.linspace(0,1,n)[:,None]; a2=np.linspace(0,2*np.pi,17); o=onda(a2,4); o[-1]=o[0]; rp=R*pie*(1+bulbo*np.exp(-ts*6)-.12*np.sin(ts*np.pi)+.05*o)+R*.05*S(.9,1,ts); cx,cz=rng.normal(size=2)*H*.05; cu=np.sin(ts*np.pi); top=H+R*cupula*.30; m.red(np.stack([rp*np.cos(a2)+cx*cu,np.broadcast_to(-.02*H+ts*(top+.02*H),(n,17)),-rp*np.sin(a2)+cz*cu],-1),uv('pie',np.broadcast_to(np.linspace(0,1,17),(n,17)),np.broadcast_to(ts,(n,17))),np.broadcast_to(1-.4*S(.8,1,ts),(n,17)))
    if anillo: k=np.array([0,.5,1.])[:,None]; q=onda(a2,6); q[-1]=q[0]; ra=R*(pie*1.0+k*.17*(1+.12*q)); m.red(np.stack([ra*np.cos(a2)+cx*.6,np.broadcast_to(H*.74-k*R*.13+q*R*.012*k,(3,17)),-ra*np.sin(a2)+cz*.6],-1),uv('berruga',np.broadcast_to(np.linspace(0,1,17),(3,17)),np.broadcast_to(k*.5,(3,17))))
    for i in range(verr): # escamas blancas sueltas
        q=rng.uniform(.0,.93)**.6; an=rng.uniform(0,6.28); j=q*14; j0=min(13,int(j)); i0=int(an/(2*np.pi)*seg)%seg; p=P[j0,i0]*(1-(j-j0))+P[j0+1,i0]*(j-j0); nn=p-np.array([0,H-R*.25,0]); nn/=np.linalg.norm(nn); X=np.cross(nn,[.3,.1,.9]); X/=np.linalg.norm(X); Y=np.cross(nn,X); e=R*rng.uniform(.045,.10)*(1-.3*q); k=np.linspace(0,1,4)[:,None]; g=np.linspace(0,2*np.pi,8); w=1+.25*onda(g,3)*.6; w[-1]=w[0]; ru=e*np.sin(k*np.pi/2)*w; al_=e*.55*np.cos(k*np.pi/2)*np.ones(8)-e*.12; m.red((p+ru[...,None]*(np.cos(g)[None,:,None]*X+np.sin(g)[None,:,None]*Y)+al_[...,None]*nn),uv('berruga',np.broadcast_to(np.linspace(0,1,8),(4,8)),np.broadcast_to(k,(4,8))))
    return m
def morilla(H,R): # cono con alveolos
    m=Mo(); h,w=52,72; v=np.linspace(0,1,h)[:,None]; a=np.linspace(0,2*np.pi,w+1); per=np.sin(np.clip(v*1.0+.0,0,1)*np.pi)**.62*(1-.42*v)+.02; nc=95; cu=rng.uniform(0,1,nc)*2*np.pi; cv_=(np.arange(nc)+rng.uniform(.1,.9,nc))/nc; d=np.full((3,h,w+1),9.)
    for x,y in zip(cu,cv_): da=np.abs((a-x+np.pi)%(2*np.pi)-np.pi)[None]*(.35+.65*np.sin(np.clip(v,.05,.95)*np.pi)); q=np.sqrt((da*1.25)**2+((v-y)*3.9)**2); d=np.sort(np.concatenate([d,q[None]]),0)[:3]
    cr=np.clip((d[1]-d[0])*5.2,0,1)**.7; r=R*per*(1.10-.30*cr); al=H*.40+H*.60*v; al=al+.0; ao=1-.72*cr*S(0,.06,v)*S(1,.95,v); m.red(np.stack([r*np.cos(a),np.broadcast_to(al,r.shape),-r*np.sin(a)],-1)[::-1],uv('morilla',np.broadcast_to(np.linspace(0,1,w+1),r.shape),np.broadcast_to(1-v,r.shape)[::-1]),ao[::-1])
    t=np.linspace(0,1,9)[:,None]; a2=np.linspace(0,2*np.pi,21); o=onda(a2,6); o[-1]=o[0]; rp=R*.50*(1+.18*np.exp(-t*5)+.06*o); m.red(np.stack([rp*np.cos(a2),np.broadcast_to(-.02*H+t*H*.46,rp.shape),-rp*np.sin(a2)],-1),uv('pie',np.broadcast_to(np.linspace(0,1,21),rp.shape),np.broadcast_to(.25+t*.7,rp.shape)),np.broadcast_to(1-.5*S(.8,1,t),rp.shape)); return m
def repisa(R,gr): # media luna pegada al tronco. sale hacia +Z
    m=Mo(); n,w=12,30; a=np.linspace(-np.pi*.52,np.pi*.52,w); on=onda(a,5); t=np.linspace(0,1,n)[:,None]; r=R*t*(1+.09*on*t); y=gr*(1-t**1.6)*1.0+.05*R*np.sin(t*24)*.22+.03*R*on*t; P=np.stack([r*np.sin(a),np.broadcast_to(y,r.shape),r*np.cos(a)*.86-R*.10],-1); u=np.broadcast_to(np.linspace(0,1,w),r.shape); m.red(P,uv('repisa',u,np.broadcast_to(t,r.shape)),1.,False)
    k=np.linspace(0,1,6)[:,None]; Q=P[-1][None]*(1-k[...,None])+np.array([0,-gr*1.2,-R*.1])[None,None]*k[...,None]; Q[1:,:,1]-=gr*.14*(1-k[1:]); m.red(Q,uv('berruga',np.broadcast_to(np.linspace(0,1,w),(6,w)),np.broadcast_to(k*.9,(6,w))),np.broadcast_to(.75-.45*k,(6,w)),False); return m
def rot(y,x=0,z=0): cy,sy,cx,sx,cz,sz=math.cos(y),math.sin(y),math.cos(x),math.sin(x),math.cos(z),math.sin(z); return np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])@np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]])@np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]])
def grupo(nom,L): 
    g=Mo()
    for o,x,z,e,inc in L: g.junta(o,rot(rng.uniform(0,6.28),inc*rng.normal(),inc*rng.normal())*e,(x,0,z))
    g.guarda(nom)
grupo('hongo_0',[(seta(.075,.052),0,0,1,.10),(seta(.060,.040,cupula=.8),.085,.03,1,.12),(seta(.050,.045,cupula=.45),-.07,.06,1,.14),(seta(.032,.020,cupula=1.0,lam=22,seg=26),-.02,-.075,1,.1),(seta(.026,.016,cupula=1.05,lam=20,seg=24),.05,-.06,1,.1)])
grupo('hongo_1',[(seta(.130,.072,'rojo',cupula=.42,verr=46,anillo=True,pie=.15,bulbo=.6),0,0,1,.05),(seta(.085,.046,'rojo',cupula=.95,verr=30,anillo=True,pie=.20,bulbo=.7,lam=36),.10,.05,1,.08),(seta(.045,.030,'rojo',cupula=1.15,verr=22,pie=.36,bulbo=.5,lam=24,seg=28),-.06,.075,1,.08)])
grupo('hongo_2',[(morilla(.105,.030),0,0,1,.08),(morilla(.080,.025),.075,.02,1,.1),(morilla(.060,.021),-.05,.05,1,.12)])
L=[]; 
for i in range(15): r=.055*math.sqrt(rng.random()); an=rng.uniform(0,6.28); e=rng.uniform(.65,1.15); L.append((seta(.070,.013,'fino',cupula=1.25,lam=14,seg=18,pie=.10,bulbo=.1),r*math.cos(an),r*math.sin(an),e,.20))
grupo('hongo_3',L)
g=Mo(); 
for x,y,R,gr in ((0,0,.085,.030),(.035,.075,.060,.022),(-.05,.115,.070,.024),(.02,-.07,.050,.018),(-.045,-.045,.036,.014),(.05,.155,.036,.013)): g.junta(repisa(R,gr),rot(rng.normal()*.12,.06*rng.normal(),.07*rng.normal()),(x,y,0))
g.guarda('hongo_4')
grupo('hongo_5',[(seta(.055,.060,cupula=.30,rev=.4),0,0,1,.10),(seta(.045,.044,cupula=.35,rev=.3),.095,-.02,1,.12)])
