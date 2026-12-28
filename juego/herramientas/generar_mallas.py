"""Modela personajes y objetos organicos con funciones de distancia (SDF) y marching cubes. Salida: public/mallas/*.bin
Formato: u32 largo del JSON + JSON + buffers (pos f32x3, nor i8x4, dat u8x4 = material, ao, libre, libre; hueso u8x4, peso u8x4, idx u32)."""
import sys, json, math, numpy as np
from numba import njit, prange
from skimage.measure import marching_cubes
import fast_simplification as fs
OUT=sys.argv[1]
@njit(cache=True)
def h3(x,y,z,s):
    h=(x*374761393+y*668265263+z*2147483647+s*1274126177)&0xffffffff; h=((h^(h>>13))*1274126177)&0xffffffff; return ((h^(h>>16))&0xffffff)/8388608.0-1
@njit(cache=True)
def vn(x,y,z,s):
    ix=math.floor(x);iy=math.floor(y);iz=math.floor(z);fx=x-ix;fy=y-iy;fz=z-iz;ix=int(ix);iy=int(iy);iz=int(iz)
    u=fx*fx*(3-2*fx);v=fy*fy*(3-2*fy);w=fz*fz*(3-2*fz);r=0.0
    for a in range(2):
        for b in range(2):
            for c in range(2): r+=h3(ix+a,iy+b,iz+c,s)*(u if a else 1-u)*(v if b else 1-v)*(w if c else 1-w)
    return r
@njit(cache=True)
def fb(x,y,z,s,o=3):
    r=0.0;a=.5
    for i in range(o): r+=vn(x,y,z,s+i)*a; x*=2.03;y*=2.03;z*=2.03;a*=.5
    return r
@njit(cache=True)
def smin(a,b,k):
    if k<=0: return min(a,b)
    h=max(k-abs(a-b),0.0)/k; return min(a,b)-h*h*k*.25
# P: tipo, marco, a3, b3, ra, rb, k, op, hueso, grupo
@njit(cache=True)
def prim(P,F,x,y,z):
    f=int(P[1])
    if f>0:
        M=F[f]; dx=x-M[0];dy=y-M[1];dz=z-M[2]
        x=M[3]*dx+M[4]*dy+M[5]*dz; y=M[6]*dx+M[7]*dy+M[8]*dz; z=M[9]*dx+M[10]*dy+M[11]*dz
    t=int(P[0]); ax,ay,az,bx,by,bz,ra,rb=P[2],P[3],P[4],P[5],P[6],P[7],P[8],P[9]
    if t==0:
        vx=bx-ax;vy=by-ay;vz=bz-az; L=vx*vx+vy*vy+vz*vz+1e-12; q=((x-ax)*vx+(y-ay)*vy+(z-az)*vz)/L; q=0. if q<0 else 1. if q>1 else q
        dx=x-ax-vx*q;dy=y-ay-vy*q;dz=z-az-vz*q; return math.sqrt(dx*dx+dy*dy+dz*dz)-(ra+(rb-ra)*q)
    if t==1:
        dx=(x-ax)/bx;dy=(y-ay)/by;dz=(z-az)/bz; k0=math.sqrt(dx*dx+dy*dy+dz*dz); ex=dx/bx;ey=dy/by;ez=dz/bz; k1=math.sqrt(ex*ex+ey*ey+ez*ez)+1e-9; return k0*(k0-1)/k1 if k0>.05 else -min(bx,by,bz)
    if t==2:
        dx=abs(x-ax)-bx+ra;dy=abs(y-ay)-by+ra;dz=abs(z-az)-bz+ra; return math.sqrt(max(dx,0)**2+max(dy,0)**2+max(dz,0)**2)+min(max(dx,dy,dz),0.)-ra
    if t==3:  # trapecio: a=(cx,y0,z0c) b=(hx0,y1,hz0) ra=hx1 rb=hz1, centro z arriba en az2 -> usa P[14]
        h=(by-ay); q=(y-ay)/h; q=0. if q<0 else 1. if q>1 else q; hx=bx+(ra-bx)*q; hz=bz+(rb-bz)*q; cz=az+(P[14]-az)*q
        dx=(abs(x-ax)-hx)*.95;dz=(abs(z-cz)-hz)*.9;dy=max(ay-y,y-by); return math.sqrt(max(dx,0)**2+max(dy,0)**2+max(dz,0)**2)+min(max(dx,dy,dz),0.)-.03
    if t==4:  # cilindro con eje x: bx=media altura, ra=radio, rb=redondeo
        dr=math.sqrt((y-ay)**2+(z-az)**2)-ra+rb; dx=abs(x-ax)-bx+rb; return math.sqrt(max(dr,0)**2+max(dx,0)**2)+min(max(dr,dx),0.)-rb
    return 1e9
@njit(cache=True)
def grupo(PR,F,g,x,y,z):
    d=1e9
    for i in range(PR.shape[0]):
        if int(PR[i,13])!=g: continue
        q=prim(PR[i],F,x,y,z)
        if PR[i,11]==0: d=smin(d,q,PR[i,10])
        else: d=-smin(-d,q,PR[i,10])
    return d
# G por grupo: inflado, amp pliegues, frec, estirado vertical, agujeros, modo, material
@njit(cache=True)
def ev(PR,F,G,x,y,z):
    m=1e9; mi=0
    for g in range(G.shape[0]):
        d=grupo(PR,F,g,x,y,z)-G[g,0]
        if d<.12 and d>-.12:
            if G[g,1]!=0:
                fr=G[g,2]; n=fb(x*fr,y*fr*G[g,3],z*fr,31+g,3); d+=G[g,1]*(1-abs(n)*3.2)
            if G[g,4]>0:
                n=fb(x*7.5,y*7.5,z*7.5,77+g,3)
                if n>G[g,4]: d+=min(.05,(n-G[g,4])*.6)
            if G[g,5]==1:   # tunica: pliegues verticales
                an=math.atan2(z,x); s=max(0.,min(1.,(1.35-y)/1.2)); w=vn(x*3,y*1.2,z*3,5)*1.5
                d+=s*(.020*math.sin(an*11+w+y*.8)+.014*math.sin(an*17+w*2+1.7)+.010*math.sin(an*29-w*2))-.012*s
            if G[g,5]==2:   # corteza: surcos a lo largo
                n=vn(x*34,y*3.1,z*34,9)+.5*vn(x*75,y*7,z*75,10); d+=.0115*n-.010*max(0.,1-abs(vn(x*21,y*1.3,z*21,14))*3.5)+.020*vn(x*9,y*1.7,z*9,12)
            if G[g,5]==3:   # roca
                n=fb(x*1.7,y*1.7,z*1.7,int(G[g,2])+3,4); c=1-abs(vn(x*1.3+n,y*1.9,z*1.3,int(G[g,2])+9)); d+=n*.16-.05*c**6+.012*vn(x*14,y*14,z*14,3)
        if d<m: m=d; mi=g
    return m,mi
@njit(parallel=True,cache=True)
def rejilla(PR,F,G,o,h,n):
    A=np.empty((n[0],n[1],n[2]),np.float32)
    for i in prange(n[0]):
        for j in range(n[1]):
            for k in range(n[2]): A[i,j,k]=ev(PR,F,G,o[0]+i*h,o[1]+j*h,o[2]+k*h)[0]
    return A
@njit(parallel=True,cache=True)
def extras(PR,F,G,V,H,nb):
    n=V.shape[0]; N=np.empty((n,3),np.float32); M=np.empty(n,np.uint8); AO=np.empty(n,np.float32); W=np.zeros((n,max(nb,1)),np.float32); e=H*.6
    for i in prange(n):
        x,y,z=V[i]; a=ev(PR,F,G,x+e,y,z)[0]-ev(PR,F,G,x-e,y,z)[0];b=ev(PR,F,G,x,y+e,z)[0]-ev(PR,F,G,x,y-e,z)[0];c=ev(PR,F,G,x,y,z+e)[0]-ev(PR,F,G,x,y,z-e)[0]
        l=math.sqrt(a*a+b*b+c*c)+1e-12; a/=l;b/=l;c/=l; N[i,0]=a;N[i,1]=b;N[i,2]=c; M[i]=ev(PR,F,G,x,y,z)[1]; o=0.0
        for s in (.012,.03,.07): o+=max(0.,min(1.,ev(PR,F,G,x+a*s,y+b*s,z+c*s)[0]/s))
        AO[i]=o/3
        if nb>0:
            D=np.full(nb,1e9)
            for p in range(PR.shape[0]):
                if PR[p,11]!=0: continue
                q=prim(PR[p],F,x,y,z); bb=int(PR[p,12])
                if q<D[bb]: D[bb]=q
            for q in range(nb): W[i,q]=D[q]
    return N,M,AO,W
class Modelo:
    def __init__(s): s.P=[]; s.F=[[0]*12]; s.G=[]; s.huesos=[]
    def grupo(s,inf=0,amp=0,fr=9,est=1,aguj=0,modo=0): s.G.append([inf,amp,fr,est,aguj,modo,0]); return len(s.G)-1
    def marco(s,o,R): s.F.append(list(o)+list(np.array(R,float).T.ravel())); return len(s.F)-1   # R columnas = ejes locales
    def cono(s,g,a,b,ra,rb,k=.03,h=0,f=0,op=0): s.P.append([0,f,*a,*b,ra,rb,k,op,h,g,0])
    def elip(s,g,c,r,k=.03,h=0,f=0,op=0): s.P.append([1,f,*c,*r,0,0,k,op,h,g,0])
    def caja(s,g,c,r,rd=.01,k=0,h=0,f=0,op=0): s.P.append([2,f,*c,*r,rd,0,k,op,h,g,0])
    def trap(s,g,c0,y1,h0,h1,z1,k=0,op=0): s.P.append([3,0,c0[0],c0[1],c0[2],h0[0],y1,h0[1],h1[0],h1[1],k,op,0,g,z1])
    def cil(s,g,c,hx,ra,rd=.02,k=0,op=0): s.P.append([4,0,*c,hx,0,0,ra,rd,k,op,0,g,0])
    def hueso(s,n,p,pos): s.huesos.append((n,p,list(map(float,pos)))); return len(s.huesos)-1
    def exportar(s,nom,h,lo,hi,tris=None,suelo=None):
        PR=np.array(s.P,np.float64);F=np.array(s.F,np.float64);G=np.array(s.G,np.float64); o=np.array(lo,np.float64); n=np.ceil((np.array(hi)-o)/h).astype(np.int64)
        A=rejilla(PR,F,G,o,h,n); V,I,_,_=marching_cubes(A,0,spacing=(h,h,h)); V=(V+o).astype(np.float32); I=I[:,::-1].astype(np.int32) if False else I.astype(np.int32)
        if tris and len(I)>tris: V,I=fs.simplify(V,I,1-tris/len(I),agg=4); V=V.astype(np.float32); I=I.astype(np.int32)
        nb=len(s.huesos); N,M,AO,D=extras(PR,F,G,V.astype(np.float64),h,nb)
        a=V[I[:,0]];b=V[I[:,1]];c=V[I[:,2]]; fn=np.cross(b-a,c-a); 
        if (fn*N[I[:,0]]).sum()<0: I=I[:,::-1]
        cab={'n':len(V),'t':len(I),'huesos':[{'n':q[0],'p':q[1],'pos':q[2]} for q in s.huesos]}; buf=[V.tobytes(),np.c_[(N*127).astype(np.int8),np.zeros(len(V),np.int8)].tobytes(),np.c_[M,(AO*255).astype(np.uint8),np.zeros((len(V),2),np.uint8)].astype(np.uint8).tobytes()]
        if nb:
            par=np.array([q[1] for q in s.huesos]); ce=D.argmin(1); ok=np.zeros((nb,nb),bool)
            for i in range(nb):
                ok[i,i]=True
                if par[i]>=0: ok[i,par[i]]=ok[par[i],i]=True
            d=D-D.min(1)[:,None]; w=np.exp(-d/.022)*ok[ce]; w/=w.sum(1)[:,None]; ix=np.argsort(-w,1)[:,:4]; ww=np.take_along_axis(w,ix,1)
            if ix.shape[1]<4: q=4-ix.shape[1]; ix=np.c_[ix,np.zeros((len(ix),q),int)]; ww=np.c_[ww,np.zeros((len(ix),q))]
            ww/=ww.sum(1)[:,None]; wi=np.round(ww*255).astype(int); wi[:,0]+=255-wi.sum(1); buf+=[ix.astype(np.uint8).tobytes(),wi.astype(np.uint8).tobytes()]
        buf.append(I.astype(np.uint32).tobytes()); j=json.dumps(cab).encode(); j+=b' '*((4-len(j)%4)%4)
        open(f'{OUT}/{nom}.bin','wb').write(np.uint32(len(j)).tobytes()+j+b''.join(buf)); print(f'{nom:14s} {len(V):7d} v {len(I):7d} t  {V.min(0).round(2)} {V.max(0).round(2)}',flush=True)
A=lambda *v: np.array(v,float)
def nz(v): v=np.array(v,float); return v/np.linalg.norm(v)
def base(y,z):  # ejes: y dado, z aproximado
    y=nz(y); x=nz(np.cross(y,z)); return np.stack([x,y,np.cross(x,y)],1)
def mano(m,g,mun,R,curl,pulgar,h,esp=-1,esc=1.,sep=.06,k=.010):
    """R columnas: x=lado del pulgar, y=dedos, z=palma. esp=+-1 cambia de mano"""
    f=m.marco(mun,np.array(R)); S=lambda x,y,z:(x*esc*esp,y*esc,z*esc)
    kn=[(.030,.090),(.010,.096),(-.011,.091),(-.031,.080)]; L=[(.045,.027,.021),(.050,.031,.022),(.046,.029,.022),(.036,.021,.019)]
    m.elip(g,S(.0,.045,.0),(.040*esc,.050*esc,.0155*esc),.02,h,f); m.elip(g,S(.026,.032,.010),(.018*esc,.034*esc,.016*esc),.02,h,f)
    for i,((x,y),l) in enumerate(zip(kn,L)):
        m.cono(g,S(x*.55,.012,0),S(x,y,-.002),.013*esc,.0112*esc,.014,h,f); c=curl[i] if isinstance(curl[0],(list,tuple)) else curl; a=0.; p=np.array([x,y,-.001]); sx=sep*(1.5-i)
        for q,(ll,cc) in enumerate(zip(l,c)):
            a+=cc; d=np.array([math.sin(sx)*math.cos(a),math.cos(a)*math.cos(sx),math.sin(a)]); r0=(.0102,.0092,.0083)[q]*(.92 if i==3 else 1); r1=(.0092,.0083,.0072)[q]*(.92 if i==3 else 1); e=p+d*ll; m.cono(g,S(*p),S(*e),r0*esc,r1*esc,k*.6,h,f); 
            if q<2: m.elip(g,S(*(e-np.array([0,0,.0015]))),(.0088*esc,)*3,.006,h,f)
            p=e
    p=np.array([.022,.016,.006])
    for q,(d,ll) in enumerate(zip(pulgar,(.045,.034,.027))): d=nz(d); e=p+d*ll; m.cono(g,S(*p),S(*e),(.0145,.0118,.0105)[q]*esc,(.0118,.0105,.0085)[q]*esc,k,h,f); p=e
def cabeza(m,g,c,R,h,esc=1.,pelo=None,boca=.0):
    """R columnas x,y(arriba),z(cara)"""
    f=m.marco(c,R); e=lambda *v: tuple(np.array(v)*esc)
    m.elip(g,e(0,.035,-.018),e(.074,.090,.094),.02,h,f); m.elip(g,e(0,-.035,.022),e(.057,.074,.066),.045,h,f); m.elip(g,e(0,-.088,.046),e(.026,.018,.024),.03,h,f)
    for s in (-1,1):
        m.elip(g,e(s*.036,-.012,.058),e(.022,.018,.020),.022,h,f); m.elip(g,e(s*.030,.034,.074),e(.027,.009,.014),.014,h,f); m.elip(g,e(s*.040,-.05,.036),e(.024,.030,.030),.03,h,f)
        m.elip(g,e(s*.031,.012,.094),e(.0165,.0125,.018),.012,h,f,1); m.elip(g,e(s*.031,.011,.071),e(.0125,)*1+e(.0125,.0125),.004,h,f); m.elip(g,e(s*.075,-.004,-.012),e(.008,.028,.018),.008,h,f); m.elip(g,e(s*.045,-.040,.070),e(.012,.022,.012),.02,h,f,1)
    m.cono(g,e(0,.022,.084),e(0,-.016,.104),.0085*esc,.0115*esc,.012,h,f); m.elip(g,e(.010,-.019,.094),e(.007,.006,.008),.006,h,f); m.elip(g,e(-.010,-.019,.094),e(.007,.006,.008),.006,h,f)
    m.elip(g,e(0,-.044,.079),e(.024,.007,.012),.008,h,f); m.elip(g,e(0,-.057-boca*.5,.076),e(.021,.008,.012),.008,h,f); m.elip(g,e(0,-.0505-boca*.25,.090),e(.021,.0022+boca*.5,.014),.003,h,f,1)
    if pelo is not None:
        q=pelo; m.elip(q,e(0,.048,-.028),e(.080,.088,.092),.02,h,f); r=np.random.default_rng(4)
        for i in range(34):
            a=r.uniform(-2.7,2.7); x=math.sin(a)*.074; z=math.cos(a)*.080-.012; L=r.uniform(.07,.15) if abs(a)<1.0 else r.uniform(.12,.21); y0=.085 if abs(a)<1 else .05
            m.cono(q,e(x*.72,y0+.022,z*.72),e(x*1.04,y0-L*.45,z*1.12+(.012 if abs(a)<1 else 0)),.012*esc,.0075*esc,.010,h,f); m.cono(q,e(x*1.04,y0-L*.45,z*1.12+(.012 if abs(a)<1 else 0)),e(x*1.05+r.uniform(-.008,.008),y0-L,z*1.06+(.018 if abs(a)<1 else 0)),.0075*esc,.0025*esc,.006,h,f)
def humano(m,J,Rc,manos,pies,flaco=.86,boca=0.):
    """J: articulaciones. Grupos: 0 piel, 1 remera rota, 2 pantalon, 3 pelo"""
    piel=m.grupo(); rem=m.grupo(.009,.0085,8,.8,.235); pan=m.grupo(.008,.008,9,.7,.30); pelo=m.grupo(0,.004,30,.3); H=m.huesos; ix={h[0]:i for i,h in enumerate(H)}; b=lambda n: ix.get(n,0); f=flaco
    pv,s1,s2,ch,nk,hd=J['pelvis'],J['s1'],J['s2'],J['pecho'],J['cuello'],J['cabeza']
    lad=nz(J['cadD']-J['cadI']); 
    def tor(g):
        m.cono(g,J['cadI']*.8+pv*.2,J['cadD']*.8+pv*.2,.088*f,.088*f,.05,b('pelvis')); m.cono(g,pv,s1,.105*f,.090*f,.05,b('pelvis')); 
        for s in (-1,1): m.cono(g,s1+lad*s*.035,s2+lad*s*.055,.082*f,.088*f,.05,b('torso')); m.cono(g,s2+lad*s*.055,ch+lad*s*.060,.090*f,.086*f,.05,b('pecho'))
        m.cono(g,ch,nk*.6+ch*.4,.095*f,.065*f,.05,b('pecho')); m.cono(g,J['homI']*.88+ch*.12,J['homD']*.88+ch*.12,.050*f,.050*f,.05,b('pecho'))
    tor(piel); tor(rem)
    m.cono(piel,ch*.35+nk*.65,hd-(hd-nk)*.25,.050,.045,.035,b('cuello'))
    # vertebras, escapulas y costillas marcadas
    cad=[pv,s1,s2,ch,nk]; atras=J.get('atras',A(0,0,-1))
    for i in range(4):
        for t in (.1,.4,.7): p=cad[i]*(1-t)+cad[i+1]*t; q=nz(np.cross(cad[i+1]-cad[i],lad)); q=q if np.dot(q,atras)>0 else -q; m.elip(piel,p+q*(.092*f+(.004 if i>1 else .012)),(.010,.012,.011),.022,b(['pelvis','torso','pecho','pecho'][i]))
    for s,n in ((-1,'I'),(1,'D')):
        ho,co,mu=J['hom'+n],J['cod'+n],J['mun'+n]; m.elip(piel,ho,(.050*f,)*3,.03,b('brazo'+n)); m.cono(piel,ho,co,.041*f,.031*f,.03,b('brazo'+n)); m.elip(piel,co,(.034*f,)*3,.012,b('ante'+n)); m.cono(piel,co,co*.55+mu*.45,.036*f,.032*f,.02,b('ante'+n)); m.cono(piel,co*.55+mu*.45,mu,.032*f,.022,.02,b('ante'+n))
        m.elip(rem,ho,(.056*f,)*3,.03,b('brazo'+n)); m.cono(rem,ho,ho*.42+co*.58,.050*f,.054*f,.03,b('brazo'+n))
        R,cu,pu=manos[n]; mano(m,piel,mu,R,cu,pu,b('mano'+n),esp=s,sep=.10)
        ca,ro,to=J['cad'+n],J['rod'+n],J['tob'+n]
        for g,e in ((piel,0),(pan,.010)):
            fin=to if g==piel else ro*.38+to*.62
            m.cono(g,ca,ro,.076*f+e,.047*f+e,.035,b('muslo'+n)); m.elip(g,ro,(.050*f+e,)*3,.02,b('pierna'+n))
            if g==piel: m.cono(g,ro,ro*.6+to*.4,.045*f,.047*f,.03,b('pierna'+n)); m.cono(g,ro*.6+to*.4,to,.045*f,.028,.03,b('pierna'+n))
            else: m.cono(g,ro,fin,.046+e,.054+e,.03,b('pierna'+n))
        pie,arr=pies[n]; d=nz(pie-to); m.elip(piel,to,(.032,)*3,.015,b('pie'+n)); l=nz(np.cross(d,arr)); m.cono(piel,to-d*.035-arr*.028,to+d*.10-arr*.038,.030,.024,.03,b('pie'+n)); m.cono(piel,to-arr*.01,to+d*.11-arr*.038,.030,.022,.03,b('pie'+n))
        for i in range(5): p=to+d*(.115-.005*abs(i-1))-arr*.044+l*(i-2)*.0165*s; m.cono(piel,p,p+d*(.036-.004*i)-arr*.006,.0115-.0008*i,.0095-.0008*i,.008,b('pie'+n))
    m.cono(pan,J['cadI']*.85+pv*.15,J['cadD']*.85+pv*.15,.096*f,.096*f,.05,b('pelvis')); m.cono(pan,pv,pv*.55+s1*.45,.108*f,.100*f,.04,b('pelvis'))
    cabeza(m,piel,hd,Rc,b('cabeza'),1.0,pelo,boca)

def joven():
    m=Modelo(); D=lambda x,y,z:(A(-x,y,z),A(x,y,z)); J=dict(pelvis=A(0,.31,-.25),s1=A(0,.45,-.20),s2=A(0,.565,-.06),pecho=A(0,.57,.09),cuello=A(0,.525,.20),cabeza=A(0,.555,.325),atras=A(0,1,-1))
    for n,(a,b_) in dict(hom=D(.165,.49,.14),cod=D(.225,.245,.20),mun=D(.175,.062,.36),cad=D(.10,.28,-.24),rod=D(.275,.50,.05),tob=D(.245,.085,-.03)).items(): J[n+'I']=a; J[n+'D']=b_
    q=m.hueso('pelvis',-1,J['pelvis']); t=m.hueso('torso',q,J['s1']); p=m.hueso('pecho',t,J['s2']); c=m.hueso('cuello',p,J['cuello']); m.hueso('cabeza',c,J['cuello']*.45+J['cabeza']*.55)
    for n in 'ID': br=m.hueso('brazo'+n,p,J['hom'+n]); an=m.hueso('ante'+n,br,J['cod'+n]); m.hueso('mano'+n,an,J['mun'+n])
    for n in 'ID': mu=m.hueso('muslo'+n,q,J['cad'+n]); pi=m.hueso('pierna'+n,mu,J['rod'+n]); m.hueso('pie'+n,pi,J['tob'+n])
    # manos apoyadas: dedos adelante, palma abajo
    ma={}
    for n,s in (('I',-1),('D',1)): Y=nz(A(s*.25,-.06,1)); Z=A(0,-1,0); X=nz(np.cross(Y,Z)); Rm=np.stack([X,Y,np.cross(X,Y)],1); ma[n]=(Rm*np.array([1,1,1]),(-.18,.42,.20),((.8,.55,.1),(.6,.8,.1),(.35,.95,.15)))
    pi={'I':(J['tobI']+A(-.05,-.0,.16),A(0,1,0)),'D':(J['tobD']+A(.05,-.0,.16),A(0,1,0))}
    Rc=base(A(0,.93,.36),A(0,-.3,1)); humano(m,J,Rc,ma,pi); m.exportar('joven',.0062,(-.42,-.02,-.45),(.42,.78,.62),70000)
def colgado():
    m=Modelo(); D=lambda x,y,z:(A(-x,y,z),A(x,y,z)); J=dict(pelvis=A(0,.93,.02),s1=A(0,1.08,.03),s2=A(0,1.22,.02),pecho=A(0,1.36,.01),cuello=A(0,1.46,.03),cabeza=A(.03,1.535,.115),atras=A(0,0,-1))
    for n,(a,b_) in dict(hom=D(.165,1.425,0),cod=D(.43,1.475,-.02),mun=D(.675,1.50,-.01),cad=D(.095,.90,.02),rod=D(.105,.485,.07),tob=D(.08,.09,.01)).items(): J[n+'I']=a; J[n+'D']=b_
    ma={}
    for n,s in (('I',-1),('D',1)): Y=nz(A(s*.8,-.6,.12)); Z=nz(A(0,-.1,1)); X=nz(np.cross(Y,Z)); ma[n]=(np.stack([X,Y,np.cross(X,Y)],1),(.35,.5,.35),((.7,.6,.2),(.4,.85,.3),(.2,.9,.35)))
    pi={'I':(J['tobI']+A(.02,-.12,.09),nz(A(0,.5,.8))),'D':(J['tobD']+A(-.02,-.12,.10),nz(A(0,.5,.8)))}
    Rc=base(nz(A(.12,.72,.70)),nz(A(.05,-.75,.70))); humano(m,J,Rc,ma,pi); m.exportar('colgado',.0066,(-.92,-.12,-.24),(.92,1.75,.36),64000)

def muneco(v):  # muñecos de arpillera, ramas, hueso y lana; cuelgan del origen, miran a +z
    m=Modelo(); r=np.random.default_rng(70+v); ar=m.grupo(inf=.001,amp=.0016,fr=46); ra=m.grupo(amp=.0009,fr=60,est=.25); la=m.grupo(amp=.0006,fr=160); ne=m.grupo(); hu=m.grupo(amp=.0007,fr=50); pe=m.grupo(amp=.0005,fr=120,est=.2)
    def rama(a,b,ga,gb,g=ra,n=4,q=.010):
        a,b=A(*a),A(*b); p=[a+(b-a)*i/n+(r.normal(0,q,3) if 0<i<n else 0) for i in range(n+1)]
        for i in range(n): m.cono(g,p[i],p[i+1],ga+(gb-ga)*i/n,ga+(gb-ga)*(i+1)/n,k=.004)
        return p
    def vueltas(c,rx,rz,n,al,g=la,gr=.0032,inc=0):
        q=None
        for i in range(n*14+1):
            t=i/14*2*math.pi; p=A(c[0]+math.cos(t)*rx,c[1]+(i/(n*14)-.5)*al+inc*math.sin(t),c[2]+math.sin(t)*rz)
            if q is not None: m.cono(g,q,p,gr,gr,k=.0015)
            q=p
    def dedos(p,d,n=4,l=.05):
        d=nz(d)
        for i in range(n): e=nz(d+r.normal(0,.42,3)); w=A(*p)+e*l*r.uniform(.7,1.3); m.cono(ra,p,w,.0036,.0018,k=.004); m.cono(ra,w,w+nz(e+A(0,-.5,.3))*l*.6,.0020,.0010,k=.002)
    cab=A(0,-.085,.0) if v!=1 else A(0,-.095,.012); inc=[.16,0,-.30][v]
    if v!=1:
        m.elip(ar,cab,(.058,.068,.056),k=.0); m.elip(ar,cab+A(.012,-.028,.012),(.042,.040,.040),k=.02); m.cono(ar,(0,-.008,0),cab+A(0,.05,0),.007,.022,k=.018)
        for s in (-1,1):
            c=cab+A(s*.023,.006+(.006 if s>0 else -.002),.049); m.elip(ar,c,(.0165,.0185,.022),k=.007,op=1); m.elip(ne,c+A(0,0,-.017),(.0145,.0165,.008),k=.001)
            if v==0:  # ojo cosido en cruz
                for a in (.8,-.8): m.cono(la,c+A(-math.cos(a)*.017,-math.sin(a)*.017,.005),c+A(math.cos(a)*.017,math.sin(a)*.017,.005),.0022,.0022,k=.0012)
            else: m.cono(hu,c+A(0,0,-.006),c+A(0,.002,.004),.0052,.0044,k=.0012)
        q=[cab+A(x,-.034-.010*math.cos(x*48),.047-.35*abs(x)) for x in np.linspace(-.034,.034,9)]
        for i in range(8): m.cono(ar,q[i]+A(0,0,.008),q[i+1]+A(0,0,.008),.0055,.0055,k=.003,op=1); m.cono(ne,q[i]+A(0,0,-.007),q[i+1]+A(0,0,-.007),.0052,.0052,k=.0012)
        for i in range(0,9): m.cono(la,q[i]+A(r.normal(0,.002),.013,.003),q[i]+A(r.normal(0,.002),-.013,.003),.0019,.0019,k=.0012)
        for i in range(9): z=-.045+i*.011; m.cono(la,cab+A(.05-abs(z)*.35,z+.006,.018),cab+A(.053-abs(z)*.35,z,.032),.0016,.0016,k=.0012)
    else:  # craneo de pajaro
        m.elip(hu,cab+A(0,.012,-.012),(.036,.036,.044)); m.cono(hu,cab+A(0,.002,.016),cab+A(0,-.075,.062),.020,.0035,k=.022); m.cono(hu,cab+A(0,-.022,.008),cab+A(0,-.072,.040),.010,.003,k=.008)
        for s in (-1,1): m.elip(hu,cab+A(s*.026,.006,.014),(.0145,.016,.017),k=.006,op=1); m.elip(ne,cab+A(s*.020,.006,.010),(.011,.013,.013)); m.elip(hu,cab+A(s*.007,-.030,.046),(.0028,.009,.010),k=.002,op=1)
        m.cono(ra,(0,-.005,-.012),cab+A(0,.05,-.012),.006,.006,k=.006)
    cu=cab+A(0,-.075,-.004)
    rama(cab+A(0,-.03,-.006),(0,-.40,0),.012,.010,n=5,q=.006); vueltas(cu+A(0,.004,.002),.024,.024,3,.024)
    if v==0:
        m.elip(ar,(0,-.235,0),(.052,.072,.040),k=.02); m.cono(ar,(0,-.18,0),(0,-.33,.002),.034,.070,k=.03); 
        for i in range(11): a=i/11*6.283; m.cono(ar,(math.cos(a)*.056,-.32,math.sin(a)*.046),(math.cos(a)*(.066+r.uniform(0,.02)),-.36-r.uniform(.0,.075),math.sin(a)*.055),.013,.0035,k=.014)
        vueltas((0,-.245,0),.056,.046,3,.05,inc=.012)
    elif v==1:
        for i in range(5): y=-.20-i*.030; w=.048-.004*abs(i-1.5); q=None
        for i in range(5):
            y=-.20-i*.030; w=.052-.005*abs(i-1.5); q=None
            for t in np.linspace(-.3,3.44,11):
                p=A(math.cos(t)*w,y+.012*math.sin(t),math.sin(t)*w*.8-.006)
                if q is not None: m.cono(ra,q,p,.0040,.0040,k=.002)
                q=p
        m.elip(ne,(0,-.255,.006),(.020,.028,.018)); vueltas((0,-.255,.006),.021,.019,6,.050); m.cono(la,(0,-.27,.02),(.012,-.40,.026),.0026,.0022,k=.0012)
    else:
        m.cono(ar,(0,-.175,0),(0,-.44,.004),.026,.060,k=.03); m.elip(ar,(0,-.19,0),(.056,.024,.034),k=.03)
        for i in range(13): a=i/13*6.283; m.cono(ar,(math.cos(a)*.050,-.43,math.sin(a)*.044),(math.cos(a)*.062,-.47-r.uniform(0,.10),math.sin(a)*.052),.011,.003,k=.012)
        for i in range(9): c=A(r.uniform(-.035,.035),r.uniform(-.38,-.20),.0); m.cono(hu,c+A(0,0,.028),c+A(r.normal(0,.008),r.normal(0,.008),.072),.0022,.0014,k=.0012); m.elip(hu,c+A(0,0,.072),(.0048,.0048,.0022),k=.0015)
        vueltas((0,-.215,0),.040,.034,2,.02)
    L=[.17,.21,.26][v]
    for s in (-1,1):
        h=A(s*.030,-.185,.0); c=h+A(s*L*.62,[.030,.055,-.10][v]*(1 if s>0 else .4),.018); w=c+A(s*L*.42,[-.05,.05,-.13][v],.035); p=rama(h,c,.0085,.0070,n=3); p=rama(c,w,.0070,.0046,n=3); dedos(w,w-c,4,.034); m.elip(ra,c,(.009,.009,.009),k=.004)
        if v==0: vueltas(tuple(c-A(s*.02,0,0)),.012,.012,2,.012)
        if v!=2: k0=A(s*.026,-.37,.0); k=k0+A(s*.022,-.085,.018); pz=k+A(s*.004,-.10,-.012); rama(k0,k,.0085,.0070,n=3); rama(k,pz,.0070,.0050,n=3); dedos(pz,A(0,-.5,.7),3,.026)
    for i in range([34,9,46][v]):
        a=r.uniform(.55,5.75)+1.57; o=cab+A(math.cos(a)*.040,.036+r.uniform(-.02,.018),math.sin(a)*.038-.006); l=r.uniform(.05,.13)*[1,.7,1.7][v]; e=o+A(math.cos(a)*.026,-l*.5,math.sin(a)*.024); f=e+A(r.normal(0,.012),-l*.6,r.normal(0,.010)); m.cono(pe,o,e,.0030,.0025,k=.002); m.cono(pe,e,f,.0025,.0012,k=.002)
    m.exportar(f'muneco{v}',.0021,(-.33,-.66,-.10),(.33,.02,.13),[15000,15000,16000][v])
def encapuchado(v):
    m=Modelo(); r=m.hueso('cuerpo',-1,(0,0,0)); t=m.hueso('torso',r,(0,1.0,0)); c=m.hueso('cabeza',t,(0,1.50,0))
    tun=m.grupo(0,.006,7,.5,0,1); cap=m.grupo(0,.007,8,.55); pi=m.grupo(); neg=m.grupo()
    m.cono(tun,(0,.03,0),(0,.95,0),.335,.185,.05,r); m.cono(tun,(0,.95,0),(0,1.30,0),.185,.165,.08,t); m.cono(tun,(-.15,1.36,0),(.15,1.36,0),.088,.088,.10,t); m.elip(tun,(0,.0,0),(.40,.06,.38),.10,r); m.caja(tun,(0,-.13,0),(.6,.13,.6),.01,.0,r,0,1)
    if v==0: br={1:((.20,1.36,.0),(.29,1.12,.16),(.24,1.30,.40)),-1:((-.20,1.36,0),(-.27,1.09,.04),(-.13,.99,.24))}
    else: br={1:((.20,1.36,.0),(.27,1.08,.02),(.20,.98,.24)),-1:((-.20,1.36,0),(-.30,1.13,.14),(-.27,1.30,.39))}
    for s,(a,b_,d) in br.items():
        a,b_,d=map(np.array,(a,b_,d)); u=nz(d-b_); m.cono(tun,a,b_,.080,.082,.05,t); m.cono(tun,b_,d,.075,.105,.04,t); m.cono(tun,b_*.5+d*.5+A(0,-.03,0),d+A(0,-.13,-.01),.05,.05,.07,t); m.cono(tun,d-u*.05,d+u*.14,.080,.110,.004,t,0,1)
        m.cono(pi,b_,d+u*.02,.036,.026,.02,t); alto=d[1]>1.2
        if alto: Y=u; Z=nz(np.cross(A(0,1,0),u))*(-s); X=nz(np.cross(Y,Z)); mano(m,pi,d+u*.02,np.stack([X,Y,np.cross(X,Y)],1),(1.25,1.45,.8),((.5,.6,.6),(-.2,.7,.75),(-.8,.35,.5)),t,esp=s,k=.008)
        else: Y=nz(u+A(-s*.5,-.2,0)); Z=nz(A(-s,-.2,-.5)); X=nz(np.cross(Y,Z)); mano(m,pi,d+u*.01,np.stack([X,Y,np.cross(X,Y)],1),(.5,.6,.4),((.7,.6,.2),(.4,.85,.3),(.2,.9,.35)),t,esp=s,k=.008)
    m.elip(cap,(0,1.60,.012),(.118,.15,.128),.05,c); t_=((.012,1.98,-.03),(.05,2.13,-.075),(.13,2.21,-.13)) if v==0 else ((.0,1.99,-.02),(-.035,2.16,-.04),(-.06,2.29,-.10)); m.cono(cap,(0,1.68,-.004),t_[0],.112,.050,.05,c); m.cono(cap,t_[0],t_[1],.050,.026,.03,c); m.cono(cap,t_[1],t_[2],.026,.009,.02,c); m.cono(cap,(0,1.60,0),(0,1.40,.0),.125,.190,.05,t); m.elip(cap,(0,1.36,.0),(.225,.075,.150),.06,t); m.elip(cap,(0,1.585,.125),(.022,.05,.028),.05,c)
    for s in (-1,1): m.elip(cap,(s*.043,1.645,.128),(.0205,.0150,.036),.005,c,0,1); m.elip(neg,(s*.043,1.645,.098),(.026,.020,.012),0,c)
    so=m.grupo()
    for i in range(22): a,b_=i/22*6.2832,(i+1)/22*6.2832; f=lambda t:(math.cos(t)*.150,1.455+.012*math.sin(t*2),math.sin(t)*.147+.004); m.cono(so,f(a),f(b_),.013,.013,.004,t)
    for q in (-.03,.025): m.cono(so,(q*.4,1.45,.155),(q,1.27,.185),.010,.009,.01,t); m.elip(so,(q,1.255,.187),(.017,.02,.017),.01,t)
    m.exportar(f'encapuchado{v}',.0092,(-.52,-.02,-.5),(.52,2.36,.62),24000)

def vigia(v):
    m=Modelo(); g=m.grupo(0,0,1,1,0,2); gr=m.grupo(); r=np.random.default_rng(90+v)
    def rama(a,d,l,w,n):
        a=np.array(a,float); d=nz(d); k=max(3,int(l/.07))
        for i in range(k):
            d=nz(d+r.normal(size=3)*.17); b=a+d*l/k; w2=max(.0045,w*(1-.82/k*(i+1)) if n==0 else w*(1-(i+1)/k*.7)); m.cono(gr,a,b,max(.0085,w*(1-i/k*.6)),max(.0078,w*(1-(i+1)/k*.6)),.008)
            if n<2 and i>0 and r.random()<.5: rama(b,d+r.normal(size=3)*.75,l*.42*(1-i/k*.4),w*.55,n+1)
            a=b
    incl=[A(0,0,0),A(.10,0,.02),A(0,-.10,.22)][v]; q=lambda x,y,z: A(x,y,z)+incl*max(0,(y-1.0)/1.7)
    for s in (-1,1):
        m.cono(g,(s*.13,.0,.0),q(s*.095,.72,.02),.050,.036,.03); m.cono(g,q(s*.095,.72,.02),q(s*.085,1.36,-.01),.040,.056,.03); m.elip(g,q(s*.095,.72,.03),(.046,.06,.046),.02)
        for i in range(4): an=i*1.6+s; m.cono(g,(s*.13,.05,0),(s*.13+math.cos(an)*.17,-.05,math.sin(an)*.17),.034,.012,.03)
    m.cono(g,q(-.07,1.38,0),q(.07,1.38,0),.070,.070,.05); m.cono(g,q(0,1.40,0),q(0,1.78,.03),.072,.066,.06); m.cono(g,q(-.05,1.80,.03),q(-.07,2.18,.0),.070,.070,.06); m.cono(g,q(.05,1.80,.03),q(.07,2.18,.0),.070,.070,.06); m.cono(g,q(-.23,2.25,-.01),q(.23,2.25,-.01),.052,.052,.06); m.cono(g,q(0,2.2,0),q(0,2.45,.04),.045,.036,.05)
    for i in range(5): m.cono(g,q(-.10,1.88+i*.065,.075),q(.10,1.88+i*.065,.075),.012,.012,.02)
    hc=q(0,2.60,.06); m.elip(g,hc,(.078,.165,.098),.05); m.elip(g,hc+A(0,-.10,.02),(.055,.10,.07),.05); m.elip(g,hc+A(.0,.05,.085),(.05,.035,.022),.03)
    B={0:((-1,(-.31,1.62,.05),(-.27,.98,.13)),(1,(.32,1.60,.02),(.30,.95,.11))),1:((-1,(-.36,1.66,.10),(-.30,1.05,.20)),(1,(.52,2.02,.12),(.70,2.42,.20))),2:((-1,(-.40,1.78,.32),(-.22,1.72,.86)),(1,(.40,1.86,.34),(.24,1.80,.92)))}[v]
    for s,c,w in B:
        c,w=np.array(c),np.array(w); m.cono(g,q(s*.25,2.25,0),c,.046,.032,.04); m.elip(g,c,(.040,)*3,.02); m.cono(g,c,w,.034,.021,.02); d=nz(w-c); m.elip(g,w+d*.04,(.034,.05,.028),.03)
        for i in range(5): l=nz(np.cross(d,A(0,0,1) if v<2 else A(0,1,0))); rama(w+d*.05+l*(i-2)*.016,d+l*(i-2)*.20+r.normal(size=3)*.06,r.uniform(.34,.52),.0135,0)
    for i in range(7): s=r.choice([-1,1]); y=r.uniform(1.5,2.5); rama(q(s*.08,y,-.05),A(s*r.uniform(.5,1),r.uniform(-.1,.7),-r.uniform(.2,.9)),r.uniform(.2,.55),.013,0)
    m.exportar(f'vigia{v}',.0085,(-.95,-.07,-.62),(1.1,3.05,1.55 if v==2 else .75),70000)

def manos_jugador():
    m=Modelo(); p=m.grupo(); man=m.grupo(.004,.0045,26,1); mano(m,p,(0,0,0),np.eye(3),((1.15,1.5,.75),(1.2,1.5,.8),(1.25,1.5,.8),(1.3,1.45,.8)),((.55,.65,.45),(.0,.75,.75),(-.75,.45,.55)),0,esp=1,sep=.02)
    m.cono(p,(0,.01,0),(0,-.08,-.0),.026,.028,.03); m.cono(man,(0,-.055,0),(.0,-.34,.02),.040,.052,.02); m.cono(man,(0,-.050,0),(0,-.068,0),.0425,.0425,.01); m.exportar('mano_farol',.0021,(-.08,-.36,-.08),(.09,.15,.11),26000)
    m=Modelo(); p=m.grupo(); man=m.grupo(.004,.0045,26,1); mano(m,p,(0,0,0),np.eye(3),((.25,.75,.65),(.22,.80,.70),(.22,.85,.75),(.25,.85,.75)),((.75,.55,.45),(.35,.75,.65),(.05,.95,.35)),0,esp=1,sep=.05)
    m.cono(p,(0,.01,0),(0,-.08,-.0),.026,.028,.03); m.cono(man,(0,-.055,0),(.0,-.34,-.03),.040,.052,.02); m.cono(man,(0,-.050,0),(0,-.068,0),.0425,.0425,.01); m.exportar('mano_celu',.0021,(-.08,-.36,-.08),(.11,.20,.11),24000)
    m=Modelo(); a=m.hueso('muslo',-1,(0,.92,0)); b=m.hueso('pierna',a,(0,.49,0)); c=m.hueso('pie',b,(0,.09,0)); j=m.grupo(0,.006,11,.7); bo=m.grupo(0,.002,30,1); su=m.grupo()
    m.cono(j,(0,.95,0),(0,.50,.005),.088,.064,.03,a); m.cono(j,(0,.50,.005),(0,.12,0),.064,.066,.04,b); m.cono(j,(0,.135,0),(0,.10,.0),.070,.074,.02,b)
    m.cono(bo,(0,.16,0),(0,.075,0),.052,.050,.02,c); m.cono(bo,(0,.055,-.045),(0,.060,.10),.044,.044,.03,c); m.elip(bo,(0,.058,.145),(.048,.042,.062),.02,c); m.caja(su,(0,.014,.045),(.046,.014,.155),.012,.0,c)
    for i in range(4): m.cono(bo,(-.022,.108-i*.010,.035+i*.024),(.022,.108-i*.010,.035+i*.024),.0045,.0045,.003,c)
    m.exportar('pierna',.0052,(-.12,-.02,-.13),(.12,1.02,.24),12000)

def rocas():
    for v in range(4):
        m=Modelo(); m.grupo(0,0,40+v*11,1,0,3); r=np.random.default_rng(v+3)
        m.elip(0,(0,.0,0),(.62,.45,.52),.2)
        for i in range(4): m.elip(0,(r.uniform(-.35,.35),r.uniform(-.12,.2),r.uniform(-.3,.3)),(r.uniform(.25,.45),r.uniform(.2,.4),r.uniform(.25,.42)),.15)
        m.exportar(f'roca{v}',.026,(-1.1,-.8,-1.1),(1.1,.95,1.1),3400)
    m=Modelo(); m.grupo(0,0,77,1,0,3); e=2.0; E=lambda c,r,k,op=0: m.elip(0,tuple(np.array(c)*e),tuple(np.array(r)*e),k,op=op)
    E((0,.42,0),(.52,.62,.45),.2); E((0,.10,.05),(.55,.30,.45),.2); E((0,.70,.33),(.40,.09,.12),.12)
    for s in (-1,1): E((s*.19,.55,.44),(.115,.085,.12),.08,1); E((s*.27,.33,.32),(.14,.14,.12),.15)
    E((0,.42,.46),(.075,.20,.10),.12); E((.02,.15,.47),(.21,.055,.12),.07,1); m.exportar('roca_cara',.032,(-1.5,-.6,-1.4),(1.5,2.5,1.5),16000)

def zapatos():
    for v,al in enumerate((.075,.15)):
        m=Modelo(); c=m.grupo(0,.0015,30,1); s=m.grupo(); m.cono(c,(0,.048,-.075),(0,.044,.05),.038,.040,.03); m.elip(c,(0,.042,.10),(.043,.034,.055),.02); m.cono(c,(0,.05,-.07),(0,al,-.075),.040,.042,.02); m.elip(c,(0,al+.035,-.07),(.031,.075,.042),.005,op=1)
        m.caja(s,(0,.011,.018),(.045,.012,.142),.010)
        for i in range(4): m.cono(c,(-.02,.075-i*.007+.012,-.01+i*.02),(.02,.075-i*.007+.012,-.01+i*.02),.0035,.0035,.003)
        m.exportar(f'zapato{v}',.0042,(-.06,-.01,-.14),(.06,.24,.18),4200)

def auto():
    m=Modelo(); ch=m.grupo(); go=m.grupo(); cr=m.grupo(); inte=m.grupo(); fa=m.grupo(); roj=m.grupo()
    # carroceria (z+ = trompa)
    m.caja(ch,(0,.60,0),(.80,.245,2.08),.10); m.trap(ch,(0,.80,1.18),.90,(.74,.88),(.70,.86),1.12,.06); m.trap(ch,(0,.80,-1.62),.92,(.74,.44),(.70,.42),-1.58,.06); m.trap(ch,(0,.86,-.22),1.40,(.735,1.02),(.585,.60),-.30,.05)
    for s in (-1,1):
        for z in (1.28,-1.28): m.cil(ch,(s*.86,.33,z),.32,.385,.02,op=1)
    m.caja(ch,(0,.24,0),(.7,.06,1.7),.03)
    m.trap(ch,(0,.40,-.32),1.345,(.70,1.02),(.545,.555),-.32,.0,1)                       # hueco interior
    for z0,z1 in ((.05,.62),(-.98,-.03)): m.trap(ch,(0,.925,(z0+z1)/2-.0),1.315,(2.,(z1-z0)/2),(2.,(z1-z0)/2*.62),(z0+z1)/2-(.12 if z0>0 else -.10),.0,1)
    m.trap(ch,(0,.955,.9),1.31,(.64,.75),(.51,.80),.7,.0,1); m.trap(ch,(0,.955,-1.35),1.30,(.62,.70),(.49,.75),-1.2,.0,1)
    for z in (.68,-.03,-1.02): m.caja(ch,(0,.70,z),(2,.20,.006),.002,0,op=1)
    m.caja(ch,(0,.905,1.99),(.5,.004,.9),.002,0,op=1)
    for s in (-1,1):
        for z in (1.28,-1.28): m.cil(go,(s*.725,.315,z),.085,.315,.035); m.cil(go,(s*.80,.315,z),.045,.185,.01,op=1); m.cil(cr,(s*.735,.315,z),.030,.19,.02); m.elip(cr,(s*.765,.315,z),(.02,.06,.06),.01)
        m.caja(cr,(s*.80,.70,-.0),(.012,.012,1.55),.005); m.elip(ch,(s*.90,.98,.60),(.09,.065,.05),.0)
        for z in (.12,-.90): m.caja(cr,(s*.815,.80,z),(.015,.012,.06),.006)
        m.cono(fa,(s*.60,.64,2.03),(s*.60,.64,2.09),.092,.092,.0); m.caja(roj,(s*.63,.66,-2.07),(.13,.065,.02),.01)
    for z,l in ((2.13,.80),(-2.13,.80)): m.caja(cr,(0,.44,z),(l,.055,.045),.03)
    for i in range(6): m.caja(cr,(0,.58+i*.028,2.075),(.44,.006,.02),.003)
    # interior: tablero, volante, butacas
    m.trap(inte,(0,.66,.72),.945,(.66,.16),(.66,.12),.78,.03); m.caja(inte,(-.34,.965,.70),(.17,.035,.09),.03,.03); m.caja(inte,(0,.40,.0),(.68,.03,1.2),.02)
    for s in (-1,1): m.caja(inte,(s*.34,.52,-.10),(.24,.09,.25),.06,.02); m.caja(inte,(s*.34,.80,-.42),(.23,.28,.07),.06,.05); m.caja(inte,(s*.34,1.10,-.45),(.12,.06,.04),.03,.02)
    m.caja(inte,(0,.52,-.95),(.60,.10,.22),.06,.02); m.caja(inte,(0,.80,-1.20),(.60,.24,.07),.06,.05)
    import itertools
    for i in range(28): a,b_=i/28*6.283,(i+1)/28*6.283; f=lambda t:(-.34+math.cos(t)*.185,.93+math.sin(t)*.165,.50-math.sin(t)*.085); m.cono(inte,f(a),f(b_),.0135,.0135,.004)
    m.elip(inte,(-.34,.925,.515),(.055,.05,.03),.02); m.cono(inte,(-.34,.93,.51),(-.34,.86,.75),.03,.035,.02)
    for a in (.2,2.94,4.71): m.cono(inte,(-.34,.925,.51),(-.34+math.cos(a)*.185,.93+math.sin(a)*.165,.50-math.sin(a)*.085),.014,.012,.01)
    m.exportar('auto',.0135,(-1.05,.0,-2.25),(1.05,1.5,2.25),150000)
T=dict(joven=joven,colgado=colgado,encap=lambda:(encapuchado(0),encapuchado(1)),vigia=lambda:[vigia(i) for i in range(3)],manos=manos_jugador,rocas=rocas,zapatos=zapatos,auto=auto)
import time
for _v in range(3): T[f'muneco{_v}']=(lambda q: (lambda: muneco(q)))(_v)
for k in (sys.argv[2:] or T): t=time.time(); T[k](); print(k,round(time.time()-t,1),'s',flush=True)
