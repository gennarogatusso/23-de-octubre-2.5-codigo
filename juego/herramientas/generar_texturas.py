"""Genera las texturas PBR del juego (2K/1K). Cada material = <n>_c.jpg (color con cavidades) + <n>_n.jpg (R,G normal, B rugosidad).
Suelo y roca parten de ambientCG Ground037 y Rock023 (CC0). Uso: python3 generar_texturas.py <carpeta_fuentes> <salida>"""
import sys, numpy as np, cv2, math, cairocffi as cairo
from numba import njit, prange
SRC, OUT = sys.argv[1], sys.argv[2]

@njit(cache=True)
def h2(ix, iy, s):
    h = (ix*374761393 + iy*668265263 + s*1274126177) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffffff) / 16777216.0

@njit(cache=True)
def pn(x, y, px, py, s):
    x0 = math.floor(x); y0 = math.floor(y); fx = x-x0; fy = y-y0
    x0 = int(x0); y0 = int(y0)
    def g(ix, iy, dx, dy):
        a = h2(ix % px, iy % py, s)*6.2831853
        return math.cos(a)*dx + math.sin(a)*dy
    u = fx*fx*fx*(fx*(fx*6-15)+10); v = fy*fy*fy*(fy*(fy*6-15)+10)
    a = g(x0,y0,fx,fy); b = g(x0+1,y0,fx-1,fy); c = g(x0,y0+1,fx,fy-1); d = g(x0+1,y0+1,fx-1,fy-1)
    return (a+(b-a)*u + ((c+(d-c)*u)-(a+(b-a)*u))*v)*1.5

@njit(parallel=True, cache=True)
def fbm(U, V, fu, fv, oc, gain, s, ridged=0):
    H, W = U.shape; R = np.zeros((H, W), np.float32)
    for j in prange(H):
        for i in range(W):
            a = 1.0; t = 0.0; n = 0.0; pu = fu; pv = fv
            for o in range(oc):
                q = pn(U[j,i]*pu, V[j,i]*pv, pu, pv, s+o*17)
                if ridged: q = 1-2*abs(q)
                t += q*a; n += a; a *= gain; pu *= 2; pv *= 2
            R[j,i] = t/n
    return R

@njit(parallel=True, cache=True)
def worley(U, V, fu, fv, s, jit=0.9):
    H, W = U.shape; F1 = np.zeros((H,W),np.float32); F2 = np.zeros((H,W),np.float32); ID = np.zeros((H,W),np.float32)
    for j in prange(H):
        for i in range(W):
            x = U[j,i]*fu; y = V[j,i]*fv; ix = int(math.floor(x)); iy = int(math.floor(y)); a=9.0; b=9.0; d=0.0
            for dy in range(-1,2):
                for dx in range(-1,2):
                    cx=(ix+dx)%fu; cy=(iy+dy)%fv
                    qx=ix+dx+.5+(h2(cx,cy,s)-.5)*jit; qy=iy+dy+.5+(h2(cx,cy,s+7)-.5)*jit
                    e=math.sqrt((qx-x)**2+(qy-y)**2)
                    if e<a: b=a; a=e; d=h2(cx,cy,s+13)
                    elif e<b: b=e
            F1[j,i]=a; F2[j,i]=b; ID[j,i]=d
    return F1,F2,ID

@njit(parallel=True, cache=True)
def piedras(N, f, s, pres, rmin, rmax):
    """capa de piedritas: altura y id"""
    A = np.zeros((N,N),np.float32); I = np.zeros((N,N),np.float32)
    for j in prange(N):
        for i in range(N):
            x=i/N*f; y=j/N*f; ix=int(x); iy=int(y); best=0.0; bid=0.0
            for dy in range(-1,2):
                for dx in range(-1,2):
                    cx=(ix+dx)%f; cy=(iy+dy)%f
                    if h2(cx,cy,s+3)>pres: continue
                    qx=ix+dx+.5+(h2(cx,cy,s)-.5)*.9-x; qy=iy+dy+.5+(h2(cx,cy,s+7)-.5)*.9-y
                    r=rmin+(rmax-rmin)*h2(cx,cy,s+11); an=h2(cx,cy,s+19)*3.14; el=.62+.38*h2(cx,cy,s+23)
                    ux=(qx*math.cos(an)+qy*math.sin(an))/r; uy=(-qx*math.sin(an)+qy*math.cos(an))/(r*el)
                    ang=math.atan2(uy,ux); w=1+.13*math.sin(ang*3+h2(cx,cy,s+29)*6)+.08*math.sin(ang*5+h2(cx,cy,s+31)*6)
                    q=math.sqrt(ux*ux+uy*uy)/w
                    if q<1:
                        z=(1-q**3.2)**.5*r*(.6+.4*el)
                        if z>best: best=z; bid=h2(cx,cy,s+37)+1e-3
            A[j,i]=best; I[j,i]=bid
    return A,I

def grid(N):
    a=(np.arange(N)+.5)/N; U,V=np.meshgrid(a,a); return U.astype(np.float64),V.astype(np.float64)
def bl(a,s):
    k=int(s*4)|1; b=cv2.copyMakeBorder(a,k,k,k,k,cv2.BORDER_WRAP); return cv2.GaussianBlur(b,(0,0),s)[k:-k,k:-k]
def normal(h,k):
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))*k; dy=(np.roll(h,-1,0)-np.roll(h,1,0))*k
    n=1/np.sqrt(dx*dx+dy*dy+1); return -dx*n, dy*n
ss=lambda a,b,x: (lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def mix(a,b,t): t=t[...,None]; return a*(1-t)+b*t
def C(r,g,b): return np.array([r,g,b],np.float32)
def guardar(n,c,h,k,r,cav=1.2,q=88):
    h=h.astype(np.float32); N=h.shape[0]
    ao=np.clip(1+(h-bl(h,N/170))*cav*k/60*8,.35,1.15)*np.clip(1+(h-bl(h,N/40))*cav*k/60*2,.6,1.1)
    c=np.clip(c*ao[...,None],0,1); srgb=np.where(c<.0031308,c*12.92,1.055*c**(1/2.4)-.055)
    cv2.imwrite(f'{OUT}/{n}_c.jpg',(srgb[...,::-1]*255+.5).astype(np.uint8),[1,q])
    nx,ny=normal(h,k); o=np.stack([np.clip(r,0,1),ny*.5+.5,nx*.5+.5],-1)
    cv2.imwrite(f'{OUT}/{n}_n.jpg',(o*255+.5).astype(np.uint8),[1,q,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
    print(n, 'media', (c.reshape(-1,3).mean(0)).round(3)); return
def lin(a): a=a.astype(np.float32)/255; return np.where(a<.04045,a/12.92,((a+.055)/1.055)**2.4)
def grietas(U,V,fu,fv,s,w):
    n=fbm(U,V,fu,fv,3,.45,s); return 1-ss(0,w,np.abs(n))
rng=np.random.default_rng(23)

# ---------- corteza viva de cipres: tiras fibrosas verticales ----------
def corteza():
    N=2048; U,V=grid(N)
    w=fbm(U,V,3,2,4,.5,1)*.035+fbm(U,V,12,4,3,.5,2)*.008; Uw=(U+w)%1
    F1,F2,ID=worley((Uw+fbm(U,V,20,9,3,.5,6)*.006)%1,V,15,2,5); g1=F2-F1
    G1,G2,ID2=worley((Uw+fbm(U,V,8,3,3,.5,3)*.01)%1,V,34,7,9); g2=G2-G1
    fib=fbm(Uw,V,150,5,3,.6,20); fib2=fbm(Uw,V,60,3,4,.55,21)
    h=ss(0,.42,g1)*.55+ss(0,.5,g2)*.25+fib2*.16+fib*.07+ID*.15
    # tiras que se despegan
    p=ss(.1,.5,fbm(U,V,9,2,3,.5,33)); h+=p*ss(.0,.25,g1)*.18
    base=mix(C(.040,.028,.021)*np.ones((N,N,3),np.float32),C(.205,.150,.112),ss(.1,.95,h))
    base=mix(base,C(.25,.235,.215),ss(.62,1.05,h+fbm(U,V,5,4,4,.5,40)*.3)*.6)
    base=mix(base,C(.16,.125,.10)*np.ones_like(base),.28*np.ones((N,N))); base*= (1+.28*(ID-.5)+.16*fib)[...,None]
    li=ss(.22,.42,fbm(U,V,7,7,5,.6,50))*ss(.4,.8,h); base=mix(base,C(.27,.30,.215),li*.6)
    guardar('corteza',base,h,26,.88-.12*li,1.4)

# ---------- madera muerta plateada ----------
def muerta():
    N=2048; U,V=grid(N)
    w=fbm(U,V,3,1,4,.5,61)*.05+fbm(U,V,9,3,3,.5,62)*.01; Uw=(U+w)%1
    fib=fbm(Uw,V,90,2,5,.62,63); f2=fbm(Uw,V,26,1,4,.5,64)
    cr=grietas(Uw,V,9,1,65,.035)*ss(-.15,.2,fbm(U,V,6,3,3,.5,66))
    cr2=grietas(Uw,V,30,2,67,.05)*ss(0,.3,fbm(U,V,9,5,3,.5,68))
    h=.6+f2*.18+fib*.13-cr*.7-cr2*.3
    c=mix(C(.26,.235,.205)*np.ones((N,N,3),np.float32),C(.47,.45,.42),ss(-.6,.6,f2+fib*.6))
    c=mix(c,C(.20,.155,.11),ss(.1,.5,fbm(U,V,4,2,4,.5,70))*.55)
    c=mix(c,C(.03,.024,.02),np.clip(cr+cr2*.7,0,1)); c=mix(c,C(.33,.37,.27),ss(.3,.5,fbm(U,V,8,8,5,.6,71))*.45)
    guardar('muerta',c,h,22,.8+0*h,1.2)

# ---------- tablon viejo (una tabla a lo ancho) ----------
def madera(N=1024,s=80):
    U,V=grid(N); nud=np.zeros((N,N)); wx=np.zeros((N,N))
    for k in range(4):
        cx,cy=rng.random(2); dx=(U-cx+.5)%1-.5; dy=(V-cy+.5)%1-.5; d=np.sqrt((dx*9)**2+(dy*3.2)**2)
        nud=np.maximum(nud,1-ss(.12,.3,d)); wx+=dx/(np.abs(dx)+.03)*np.exp(-d*1.6)*.045
    Uw=(U+wx+fbm(U,V,2,1,4,.5,s)*.05)%1
    ani=fbm(Uw,V,16,1,2,.5,s+1); ring=.5+.5*np.sin(ani*20+Uw*2*np.pi*14); fib=fbm(Uw,V,110,3,4,.6,s+2)
    cr=grietas(Uw,V,7,1,s+3,.03)*ss(-.05,.25,fbm(U,V,5,2,3,.5,s+4))
    h=.6+ring*.12+fib*.12-cr*.6-nud*.05
    c=mix(C(.15,.115,.085)*np.ones((N,N,3),np.float32),C(.33,.285,.235),np.clip(ring*.6+fib*.5+.2,0,1))
    c=mix(c,C(.30,.295,.28),ss(-.2,.4,fbm(U,V,5,2,4,.5,s+5))*.55); c=mix(c,C(.055,.036,.025),np.clip(nud*.85+cr,0,1))
    return U,V,c,h,cr
def tabla():
    U,V,c,h,cr=madera(); guardar('tabla',c,h,13,.82+0*h,1.2)
def pintura():
    U,V,c,h,cr=madera(1024,180); N=1024
    m=fbm(U,V,5,3,6,.6,190)+.35*fbm(U,V,40,8,3,.6,191)-cr*.9; p=ss(-.20,-.14,m)
    paint=C(.70,.68,.63)*(1+.10*fbm(U,V,4,2,5,.55,192))[...,None]
    paint=mix(paint,C(.36,.30,.22),ss(.08,.55,fbm(U,V,18,2,5,.6,193))*.55); paint=mix(paint,C(.25,.28,.2),ss(.25,.5,fbm(U,V,6,6,4,.6,194))*.35)
    q=np.maximum(grietas(U,V,20,7,195,.02),grietas(U,V,9,22,197,.012)*.7)*p*ss(-.1,.25,fbm(U,V,4,4,3,.5,196)); paint*= (1-.5*q)[...,None]
    guardar('pintura',mix(c,paint,p),h*(1-p*.75)+p*.62-q*.12+bl(p.astype(np.float32),2)*.0,15,.8-.22*p,1.1)

# ---------- ripio ----------
def ripio():
    N=2048; U,V=grid(N); H=fbm(U,V,8,8,5,.55,100)*.02; idm=np.zeros((N,N),np.float32); top=np.zeros((N,N),np.float32)
    for f,pr,s,z in [(18,.55,101,.55),(34,.8,102,.45),(70,.95,103,.4),(140,.95,104,.35)]:
        a,i=piedras(N,f,s,pr,.28,.6); a=a/f*18*z/.55
        m=a>top; idm=np.where(m,i,idm); top=np.maximum(a,top)
    h=H+top*1.0; pal=np.array([[.30,.285,.26],[.22,.215,.21],[.36,.33,.29],[.25,.20,.16],[.17,.165,.165],[.33,.27,.21]],np.float32)
    k=(idm*997).astype(int)%6; col=pal[k]*(.75+.5*((idm*4801)%1))[...,None]
    tie=C(.20,.165,.125)*(1+.4*fbm(U,V,60,60,3,.6,105))[...,None]
    c=mix(tie*np.ones((N,N,3),np.float32),col,ss(.02,.12,top)*ss(-.5,.2,.15+fbm(U,V,6,6,4,.6,106))*.9)
    c*=(1+.18*fbm(U,V,200,200,2,.6,107))[...,None]; guardar('ripio',c,h,34,.86-.08*ss(.3,.5,top),1.3)

# ---------- sendero de tierra compacta ----------
def sendero():
    N=2048; U,V=grid(N); b=fbm(U,V,4,4,7,.52,120); fino=fbm(U,V,90,90,4,.65,121)
    a,i=piedras(N,30,122,.10,.12,.42); a2,i2=piedras(N,90,123,.30,.15,.5); a3,i3=piedras(N,170,124,.35,.2,.5)
    top=np.maximum(np.maximum(a/30*20,a2/90*20*.9),a3/170*20*.9); idm=np.where(a>0,i,np.where(a2>0,i2,i3))
    q=grietas(U,V,14,14,125,.012)*ss(.1,.4,fbm(U,V,5,5,4,.5,126))*.6
    h=.3+b*.22+fino*.035+top*.5-q*.12
    c=mix(C(.175,.132,.096)*np.ones((N,N,3),np.float32),C(.315,.250,.185),ss(-.5,.5,b+fino*.35))
    pc=np.array([[.30,.28,.255],[.21,.205,.20],[.34,.28,.22]],np.float32)[(idm*997).astype(int)%3]
    c=mix(c,pc,ss(.0,.05,top)); c*=(1-.5*q)[...,None]
    global hojar; col,ht=hojarasca(N,900,7,.5); al=col[...,3]
    c=mix(c,col[...,:3],al*.9); h=h+ht*.10
    guardar('sendero',c,h,20,.88-.05*b,1.2)

# ---------- hojarasca dibujada (ramitas de cipres secas, hojas, palitos) ----------
def hojarasca(N,n,seed,ram=1.0):
    r=np.random.default_rng(seed); S=cairo.ImageSurface(cairo.FORMAT_ARGB32,N,N); X=cairo.Context(S)
    T=cairo.ImageSurface(cairo.FORMAT_ARGB32,N,N); Y=cairo.Context(T); Y.set_source_rgb(0,0,0); Y.paint()
    pal=[(.33,.20,.10),(.42,.28,.14),(.26,.17,.10),(.48,.36,.20),(.22,.17,.12),(.36,.22,.09),(.30,.27,.16)]
    def rep(f,x,y):
        for ox in (-N,0,N):
            for oy in (-N,0,N):
                if -140<x+ox<N+140 and -140<y+oy<N+140: f(x+ox,y+oy)
    for k in range(n):
        x,y=r.random(2)*N; a=r.random()*6.283; t=r.random(); col=np.array(pal[r.integers(len(pal))])*(.55+.7*r.random()); L=r.uniform(18,70)*N/2048*1.3; al=.55+.45*k/n
        cc=col**.45  # sRGB aprox para dibujar
        hz=.25+.75*k/n; sd=r.integers(1<<30)
        def dib(px,py):
            q=np.random.default_rng(sd)
            for Z,cl in ((X,(cc[0],cc[1],cc[2],al)),(Y,(hz,hz,hz,.9))):
                q=np.random.default_rng(sd)
                Z.save(); Z.translate(px,py); Z.rotate(a); Z.set_source_rgba(*cl); Z.set_line_cap(1)
                if t<.60*ram+.15:   # ramita de cipres seca, chata, con escamas
                    Z.set_line_width(L*.04); m=7
                    Z.move_to(0,0); Z.curve_to(L*.3,q.uniform(-.1,.1)*L,L*.7,q.uniform(-.15,.15)*L,L,0); Z.stroke()
                    for e in range(m):
                        u=(e+.7)/m*L; s=1 if e%2 else -1; l2=(1-u/L*.8)*L*.4*q.uniform(.7,1.2)
                        Z.set_line_width(L*.05); Z.move_to(u,0); Z.line_to(u+l2*.75,s*l2*.6); Z.stroke()
                        Z.set_line_width(L*.045)
                        for g in (.6,): Z.move_to(u+l2*.75*g,s*l2*.6*g); Z.line_to(u+l2*.75*g+l2*.3,s*(l2*.6*g+l2*.02)); Z.stroke()
                elif t<.9:    # hoja
                    w=L*q.uniform(.22,.4); Z.move_to(0,0); Z.curve_to(L*.3,-w,L*.75,-w*.8,L,0); Z.curve_to(L*.75,w*.8,L*.3,w,0,0); Z.fill()
                    Z.set_source_rgba(cl[0]*.7,cl[1]*.7,cl[2]*.7,.6); Z.set_line_width(max(1,L*.03)); Z.move_to(0,0); Z.line_to(L,0); Z.stroke()
                else:         # palito
                    Z.set_line_width(q.uniform(2,6)*N/2048); Z.move_to(0,0); Z.curve_to(L*.8,q.uniform(-.2,.2)*L,L*1.5,q.uniform(-.3,.3)*L,L*2.2,q.uniform(-.2,.2)*L); Z.stroke()
                Z.restore()
        rep(dib,x,y)
    A=np.ndarray((N,N,4),np.uint8,S.get_data()).astype(np.float32)/255; al=A[...,3]
    rgb=A[...,2::-1]/np.maximum(al,1e-3)[...,None]; rgb=lin(np.clip(rgb*255,0,255))
    ht=np.ndarray((N,N,4),np.uint8,T.get_data())[...,0].astype(np.float32)/255
    return np.dstack([rgb,al]), bl(ht,.8)

def bosque():
    N=2048; U,V=grid(N); a=cv2.imread(f'{SRC}/ground037_alb_ht.png',-1); n=cv2.imread(f'{SRC}/ground037_nrm_rgh.png',-1)
    a=cv2.resize(a,(N,N),interpolation=cv2.INTER_CUBIC); c=lin(a[...,2::-1]); ht=bl(a[...,3].astype(np.float32)/255,1)
    verde=np.clip((c[...,1]-np.maximum(c[...,0],c[...,2]*1.3))*9,0,1); l=c@C(.3,.55,.15)
    marr=np.stack([l*1.02,l*.76,l*.52],-1); musgo=np.stack([l*.62,l*.74,l*.34],-1)
    m=ss(.12,.45,fbm(U,V,4,4,5,.6,140)); c=mix(c*.0+marr,musgo,verde*(.15+.75*m)); c=mix(c,C(.14,.10,.07)*(1+.5*fbm(U,V,80,80,3,.6,141))[...,None],ss(.0,.5,fbm(U,V,5,5,5,.6,142))*.5)
    col,h2_=hojarasca(N,5200,11); c=mix(c,col[...,:3],col[...,3]*(1-.55*m)); h=ht*.5+h2_*.22+fbm(U,V,120,120,3,.6,143)*.03
    guardar('bosque',c*.95,h,18,.9-.05*h2_,1.3)

def laja():
    N=2048; U,V=grid(N); o=fbm(U,V,2,2,5,.45,150); e=fbm(U,V,180,180,3,.7,151); mi=worley(U,V,240,240,152)[2]
    w=fbm(U,V,4,4,5,.55,153)*.05; q=grietas(U,(V+w)%1,2,3,154,.006)*ss(-.2,.15,fbm(U,V,3,3,3,.5,158))
    est=fbm((U+w)%1,V,40,3,4,.6,155)
    h=.5+o*.25+e*.02+est*.035-q*.28
    c=mix(C(.165,.165,.165)*np.ones((N,N,3),np.float32),C(.30,.29,.275),ss(-.5,.5,o+est*.4)); c*=(.82+.36*mi)[...,None]
    li=ss(.18,.30,fbm(U,V,9,9,6,.62,156)); c=mix(c,C(.34,.36,.29),li*.55); lo=ss(.3,.4,fbm(U,V,13,13,5,.62,157)); c=mix(c,C(.40,.33,.13),lo*.35)
    c=mix(c,C(.11,.085,.06),q*.8); guardar('laja',c,h+li*.02,24,.52+.3*li+.1*e+.3*q,1.0)

def roca():
    a=cv2.imread(f'{SRC}/rock023_alb_ht.png',-1); n=cv2.imread(f'{SRC}/rock023_nrm_rgh.png',-1); N=1024; U,V=grid(N)
    c=lin(a[...,2::-1])*.95; li=ss(.15,.35,fbm(U,V,8,8,6,.62,160)); c=mix(c,C(.33,.35,.27),li*.45)
    ht=a[...,3].astype(np.float32)/255; ao=np.clip(1+(ht-bl(ht,14))*1.6,.35,1.1); c=np.clip(c*ao[...,None],0,1); s=np.where(c<.0031308,c*12.92,1.055*c**(1/2.4)-.055)
    cv2.imwrite(f'{OUT}/roca_c.jpg',(s[...,::-1]*255).astype(np.uint8),[1,90])
    o=np.dstack([np.clip(n[...,3].astype(np.float32)*.95+li*30,0,255).astype(np.uint8),n[...,1],n[...,2]]); cv2.imwrite(f'{OUT}/roca_n.jpg',o,[1,90,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])

def tejido(n,N,hu,hv,ca,cb,sucio,twill,s):
    U,V=grid(N); w1=fbm(U,V,6,6,4,.5,s)*.004; w2=fbm(U,V,6,6,4,.5,s+1)*.004
    gru=1+.45*fbm(U,V,hu//2,3,3,.5,s+2); grv=1+.45*fbm(U,V,3,hv//2,3,.5,s+3)
    a=(U+w1)*hu; b=(V+w2)*hv; A=np.abs(np.sin(np.pi*a))**.7*gru; B=np.abs(np.sin(np.pi*b))**.7*grv
    ia=np.floor(a).astype(int); ib=np.floor(b).astype(int); over=((ia+ib)%(3 if twill else 2)==0)
    h=np.where(over,A,B*.9); hil=h2v(np.where(over,ia%hu,ib%hv+500),s); fib=fbm(U,V,hu*2,hv*2,3,.6,s+5)
    c=mix(ca*np.ones((N,N,3),np.float32),cb,np.clip(h*.55+hil*.5-.1+fib*.2,0,1))
    m=ss(-.05,.5,fbm(U,V,3,3,6,.6,s+6)); c=mix(c,sucio,m*.75); m2=ss(.25,.45,fbm(U,V,7,5,5,.6,s+7)); c=mix(c,sucio*.45,m2*.6)
    guardar(n,c,h*.5+fib*.05,10,.93+0*h,1.0)
def h2v(i,s): x=np.sin(i*12.9898+s*78.233)*43758.5453; return x-np.floor(x)

def piel():
    N=1024; U,V=grid(N); po=worley(U,V,150,150,170); h=.5+ss(0,.5,po[0])*.05+fbm(U,V,12,12,5,.6,171)*.10+fbm(U,V,60,60,3,.6,172)*.05
    c=C(.40,.265,.195)*(1+.16*fbm(U,V,8,8,5,.55,173))[...,None]; c=mix(c,C(.38,.20,.155),ss(.1,.5,fbm(U,V,6,6,4,.5,174))*.4)
    d=ss(-.02,.35,fbm(U,V,5,4,7,.62,175)); c=mix(c,C(.115,.085,.06),d*.72); d2=ss(.2,.3,fbm(U,V,22,10,5,.65,176)); c=mix(c,C(.07,.05,.035),d2*.7)
    guardar('piel',c,h,14,.62+.28*d,1.0)
def chapa():
    N=1024; U,V=grid(N); ox=fbm(U,V,6,6,7,.62,200); m=ss(.18,.26,ox); po=ss(-.2,.5,fbm(U,V,3,2,6,.6,201))
    c=C(.115,.135,.13)*(1+.12*fbm(U,V,5,5,4,.5,202))[...,None]; c=mix(c,C(.21,.17,.125),po*.55)
    r=mix(C(.22,.085,.03)*np.ones((N,N,3),np.float32),C(.10,.04,.02),ss(-.4,.4,fbm(U,V,40,40,4,.6,203))); c=mix(c,r,m)
    guardar('chapa',c,.5-m*.15+m*fbm(U,V,60,60,4,.65,204)*.25,12,.42+.4*np.maximum(m,po*.7),1.0)

# ---------- atlas de follaje 4x4: color + (R nx, G alfa, B ny) ----------
def follaje():
    N=4096; K=512; S=cairo.ImageSurface(cairo.FORMAT_ARGB32,N,N); X=cairo.Context(S); T=cairo.ImageSurface(cairo.FORMAT_ARGB32,N,N); Y=cairo.Context(T); Y.set_source_rgb(.5,.5,.5); Y.paint()
    r=np.random.default_rng(5)
    def tr(pts,w,col,hz=.6):
        for Z,cl in ((X,(*col,1)),(Y,(hz,hz,hz,1))):
            Z.set_source_rgba(*cl); Z.set_line_cap(1); Z.set_line_join(1); Z.set_line_width(w); Z.move_to(*pts[0])
            for p in pts[1:]: Z.line_to(*p)
            Z.stroke()
    def hoja(x,y,a,L,w,col,hz=.8,punta=1.,nerv=True):
        g=r.uniform(.8,1.2)
        for q,Z in enumerate((X,Y)):
            Z.save(); Z.translate(x,y); Z.rotate(a); Z.move_to(0,0); Z.curve_to(L*.25,-w,L*.7*punta,-w,L,0); Z.curve_to(L*.7*punta,w,L*.25,w,0,0)
            if q==0:
                gr=cairo.LinearGradient(0,-w,0,w); gr.add_color_stop_rgba(0,*[min(1,c*g*1.12) for c in col],1); gr.add_color_stop_rgba(.5,*[c*g*.85 for c in col],1); gr.add_color_stop_rgba(1,*[c*g for c in col],1); Z.set_source(gr); Z.fill()
                if nerv: Z.set_source_rgba(*[min(1,c*g*1.35) for c in col],.6); Z.set_line_width(max(.8,w*.09)); Z.move_to(0,0); Z.line_to(L*.95,0); Z.stroke()
            else:
                gr=cairo.LinearGradient(0,-w,0,w); gr.add_color_stop_rgba(0,hz-.18,hz-.18,hz-.18,1); gr.add_color_stop_rgba(.45,hz+.1,hz+.1,hz+.1,1); gr.add_color_stop_rgba(.55,hz-.02,hz-.02,hz-.02,1); gr.add_color_stop_rgba(1,hz-.18,hz-.18,hz-.18,1); Z.set_source(gr); Z.fill()
            Z.restore()
    def cel(i,j,f):
        for Z in (X,Y): Z.save(); Z.scale(2,2); Z.rectangle(i*K,j*K,K,K); Z.clip(); Z.translate(i*K+K/2,(j+1)*K-6)
        f()
        for Z in (X,Y): Z.restore()
    def cipres(L,verde,seco,dens):
        """ramita chata: eje, ramas alternas a 45 grados y escamas"""
        def rama(x,y,a,l,nv):
            m=max(4,int(l/(13 if nv<2 else 6.5))); px,py=x,y; aa=a
            for e in range(m):
                t=e/m; aa+=r.uniform(-.05,.05); st=l/m; qx,qy=px+math.cos(aa)*st,py+math.sin(aa)*st
                w=(1-t*.6)*(5.0 if nv==0 else 4.0 if nv==1 else 3.6)
                col=np.array(verde)*r.uniform(.75,1.25)
                if r.random()<seco: col=np.array([.42,.27,.13])*r.uniform(.7,1.2)
                if nv==0 and t<.55: tr([(px,py),(qx,qy)],w*1.0,(.24,.17,.12),.7)
                hoja(px,py,aa+.38,st*1.6,w*.62,col,.72+nv*.05,nerv=False); hoja(px,py,aa-.38,st*1.6,w*.62,col*.92,.72+nv*.05,nerv=False)
                if nv<2 and e>0 and r.random()<dens:
                    s=1 if e%2 else -1; rama(qx,qy,aa+s*r.uniform(.6,.85),l*(.52 if nv==0 else .42)*(1-t*.72)*r.uniform(.8,1.15),nv+1)
                px,py=qx,qy
        rama(0,0,-math.pi/2+r.uniform(-.05,.05),L,0)
    g=(.205,.265,.135)
    cel(0,0,lambda:cipres(470,g,.03,.95)); cel(1,0,lambda:cipres(480,(.225,.275,.13),.06,.9)); cel(2,0,lambda:cipres(440,(.185,.25,.14),.02,1.0))
    def seca():
        def ra(x,y,a,l,w,n):
            m=8; px,py=x,y
            for e in range(m):
                a+=r.uniform(-.16,.16); qx,qy=px+math.cos(a)*l/m,py+math.sin(a)*l/m; k=.36*r.uniform(.8,1.15); tr([(px,py),(qx,qy)],w*(1-e/m*.7),(k*1.04,k*.97,k*.88),.8)
                if n<3 and r.random()<.8: ra(qx,qy,a+r.choice([-1,1])*r.uniform(.5,.95),l*r.uniform(.35,.6)*(1-e/m*.5),w*.55,n+1)
                px,py=qx,qy
        ra(0,0,-math.pi/2,470,7.5,0)
    cel(3,0,seca)
    def ramo(col,L,w,n,al=.75,l=430,colt=(.25,.17,.12),opu=False,serr=0,extra=None,punta=1.,ram=3):
        def f():
            def ra(a,l,x,y,nn,pr):
                px,py=x,y
                for e in range(nn):
                    a+=r.uniform(-.09,.09); qx,qy=px+math.cos(a)*l/nn,py+math.sin(a)*l/nn; tr([(px,py),(qx,qy)],4.5*(1-e/nn*.6)*(1-.25*pr),colt,.55)
                    for s in ((-1,1) if opu else ((1 if e%2 else -1),)):
                        c=np.array(col)*r.uniform(.72,1.28); hoja(qx,qy,a+s*al*r.uniform(.75,1.2),L*r.uniform(.7,1.15)*(1-e/nn*.3),w*r.uniform(.8,1.15),c,punta=punta)
                        if extra: extra(qx,qy,a,s)
                    if pr<1 and e>1 and e%ram==0: ra(a+(1 if e%2 else -1)*r.uniform(.5,.8),l*.55*(1-e/nn*.4),qx,qy,int(nn*.55),1)
                    px,py=qx,qy
                hoja(px,py,a,L*.8,w*.8,np.array(col)*1.1)
            ra(-math.pi/2,l,0,0,n,0)
        return f
    cel(0,1,ramo((.28,.33,.17),88,36,8,.9,400,punta=1.05))               # radal
    cel(1,1,ramo((.25,.34,.15),40,11,22,.7,450,ram=3))                    # maiten
    cel(2,1,ramo((.38,.34,.14),36,15,18,.8,440,ram=3))                    # nire
    def esp(x,y,a,s):
        for d in (-.9,0,.9): tr([(x,y),(x+math.cos(a+s*.5+d)*17,y+math.sin(a+s*.5+d)*17)],1.5,(.55,.45,.28),.7)
    cel(3,1,ramo((.16,.23,.12),30,11,24,1.0,450,extra=esp,ram=3))         # michay
    cel(0,2,ramo((.24,.31,.15),64,21,10,.85,420,(.33,.13,.10),opu=True))  # maqui
    def esc(x,y,a,s):
        if r.random()<.22:
            for Z,cl in ((X,(.42*r.uniform(.8,1.2),.07,.045,1)),(Y,(.95,.95,.95,1))): Z.set_source_rgba(*cl); Z.save(); Z.translate(x+s*16,y+8); Z.scale(1,1.35); Z.arc(0,0,8.5,0,6.3); Z.fill(); Z.restore()
    cel(1,2,ramo((.26,.31,.16),34,13,15,.95,440,(.30,.15,.10),extra=esc,ram=2)) # rosa mosqueta
    def retamo():
        for k in range(46):
            a=-math.pi/2+r.normal()*.23; l=r.uniform(260,480); x,y=r.uniform(-14,14),0; p=[(x,y)]
            for e in range(9): a+=r.uniform(-.05,.05); x+=math.cos(a)*l/9; y+=math.sin(a)*l/9; p.append((x,y))
            c=np.array((.20,.27,.13))*r.uniform(.7,1.3); tr(p,3.0,c,r.uniform(.55,.9))
    cel(2,2,retamo)
    def pasto():
        for k in range(120):
            a=-math.pi/2+r.normal()*.42; l=r.uniform(150,470)*(1-abs(a+math.pi/2)*.35); x,y=r.normal()*42,0; c=np.array((.44,.36,.20) if r.random()<.75 else (.27,.31,.14))*r.uniform(.6,1.2); p=[(x,y)]; b=(a+math.pi/2)*.16+r.normal()*.05
            for e in range(8): a+=b; x+=math.cos(a)*l/8; y+=math.sin(a)*l/8; p.append((x,y))
            for e in range(8): tr(p[e:e+2],3.6*(1-e/8.5),c,.5+k/300)
    cel(3,2,pasto)
    def barba():
        for k in range(130):
            x=r.normal()*62; y=-500+abs(r.normal())*26; l=r.uniform(90,430)*math.exp(-(x/110)**2); a=math.pi/2; p=[(x,y)]
            for e in range(12): a+=r.uniform(-.3,.3); a=a*.8+math.pi/2*.2; x+=math.cos(a)*l/12; y+=math.sin(a)*l/12; p.append((x,y))
            c=np.array((.39,.42,.31))*r.uniform(.65,1.2); tr(p,2.0,c,r.uniform(.5,.9))
    cel(0,3,barba)
    def helecho():
        for k in range(9):
            a=-math.pi/2+(k-4)*.27+r.uniform(-.08,.08); l=r.uniform(330,470); x,y=0,0
            for e in range(26):
                a+=(k-4)*.012; qx,qy=x+math.cos(a)*l/26,y+math.sin(a)*l/26; tr([(x,y),(qx,qy)],2.4,(.24,.2,.1),.6); w=math.sin(min(1,(e+3)/9)*1.57)*(1-e/28)*62
                c=np.array((.24,.31,.13) if k%3 else (.38,.27,.12))*r.uniform(.8,1.2)
                for s in (-1,1): hoja(qx,qy,a+s*1.15,w,6,c,nerv=False)
                x,y=qx,qy
    cel(1,3,helecho)
    cel(2,3,lambda:cipres(450,(.40,.25,.12),.6,.8))                       # cipres seco
    def musgo():
        for k in range(900):
            a=r.random()*6.28; d=abs(r.normal())*95; x=math.cos(a)*d*1.6; y=-250+math.sin(a)*d*1.3; hoja(x,y,r.random()*6.28,r.uniform(12,28),4,np.array((.22,.29,.12))*r.uniform(.6,1.3),.6,nerv=False)
    cel(3,3,musgo)
    A=np.ndarray((N,N,4),np.uint8,S.get_data()).astype(np.float32).copy(); H_=np.ndarray((N,N,4),np.uint8,T.get_data())[...,0].astype(np.float32).copy()
    # hojas fotografiadas (EZ-Tree, MIT): reemplazan radal, maiten, ñire, maqui y michay
    def foto(i,j,n,tin,sat=1.,esp=False,esc=1.):
        a=cv2.imread(f'{SRC}/npm/ez/package/src/lib/assets/leaves/{n}_color.png',-1).astype(np.float32); a=a[:,::-1] if esp else a
        q=int(1024*esc); a=cv2.resize(a,(q,q),interpolation=cv2.INTER_AREA if q<1024 else cv2.INTER_CUBIC); o=np.zeros((1024,1024,4),np.float32); d=(q-1024)//2; o=a[q-1024:,d:d+1024] if q>=1024 else o
        if q<1024: o[1024-q:,(1024-q)//2:(1024-q)//2+q]=a
        al=o[...,3:]/255; l=o[...,:3]@np.array([.1,.6,.3],np.float32); c=(l[...,None]+(o[...,:3]-l[...,None])*sat)*np.array(tin[::-1],np.float32); A[j*1024:(j+1)*1024,i*1024:(i+1)*1024]=np.dstack([np.clip(c,0,255)*al,al*255]); H_[j*1024:(j+1)*1024,i*1024:(i+1)*1024]=127*(1-al[...,0])+al[...,0]*np.clip(90+l*.9,0,255)
    foto(0,1,'oak',(.80,.78,.66),.72); foto(1,1,'ash',(.72,.74,.70),.72); foto(2,1,'aspen',(.62,.74,.66),.62); foto(0,2,'ash',(.60,.70,.62),.80,True,1.12); foto(3,3,'pine',(.62,.66,.62),.70)
    al=A[...,3]/255
    rgb=np.where(al[...,None]>.02,A[...,:3]/np.maximum(al,.02)[...,None],0); m=(al>.4).astype(np.float32); acc=rgb*m[...,None]; w=m.copy()
    fill=np.zeros_like(rgb); fw=np.zeros_like(w)
    for s in (4,12,36,90): b=cv2.GaussianBlur(acc,(0,0),s); bw=cv2.GaussianBlur(w,(0,0),s); k=(bw>.004)&(fw==0); fill[k]=(b/np.maximum(bw,1e-6)[...,None])[k]; fw[k]=1
    rgb=np.where(m[...,None]>0,rgb,np.where(fw[...,None]>0,fill,np.array([40,70,60.]))); cv2.imwrite(f'{OUT}/follaje_c.jpg',np.clip(rgb,0,255).astype(np.uint8),[1,92,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
    ht=cv2.GaussianBlur(H_/255,(0,0),1.6); nx,ny=normal(ht,8)
    cv2.imwrite(f'{OUT}/follaje_n.jpg',(np.dstack([ny*.5+.5,al,nx*.5+.5])*255+.5).astype(np.uint8),[1,93,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444])
    print('follaje', al.mean())

import time; t=time.time()
SOLO=sys.argv[3:]
for f in [q for q in [corteza,muerta,tabla,pintura,ripio,sendero,bosque,laja,roca,piel,chapa,follaje] if not SOLO or q.__name__ in SOLO]: f(); print(f.__name__, round(time.time()-t,1),'s',flush=True)
if not SOLO: tejido('arpillera',1024,90,90,C(.17,.125,.075),C(.44,.345,.225),C(.13,.095,.06),False,210)
if not SOLO: tejido('tela',1024,120,120,C(.05,.052,.058),C(.17,.175,.19),C(.12,.095,.07),True,230)
