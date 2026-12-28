"""Arma public/audio: voces (Piper es_MX "ald", dominio publico), piano (Salamander, CC-BY, desafinado), pisadas y ambiente
(grabaciones CC0 de Kenney / OpenGameArt / FSD50K + sintesis). Uso: python3 generar_audio.py <fuentes> <salida>"""
import sys, os, subprocess, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt, lfilter, resample_poly, fftconvolve, resample
SRC, OUT = sys.argv[1], sys.argv[2]; SR=44100; os.makedirs(OUT,exist_ok=True)
rng=np.random.default_rng(1023)
SND=f'{SRC}/gse/package/public/sounds/'
def cargar(p):
    r=subprocess.run(['ffmpeg','-v','error','-i',p,'-f','f32le','-ac','1','-ar',str(SR),'-'],capture_output=True).stdout
    a=np.frombuffer(r,np.float32).astype(np.float64).copy(); return a-a.mean()
def cc0(n): return hp(cargar(SND+n+'.mp3'),30)
def lp(x,f,o=2): return sosfilt(butter(o,min(f,SR*.49),fs=SR,output='sos'),x)
def hp(x,f,o=2): return sosfilt(butter(o,f,'high',fs=SR,output='sos'),x)
def bp(x,a,b,o=2): return sosfilt(butter(o,[a,min(b,SR*.49)],'band',fs=SR,output='sos'),x)
def ruido(n): return rng.standard_normal(int(n))
def pitch(x,r): i=np.arange(0,len(x)-1,r); return np.interp(i,np.arange(len(x)),x)
def sumar(b,x,t,g=1.):
    i=int(t*SR); 
    if i>=len(b): return
    m=min(len(x),len(b)-i); b[i:i+m]+=x[:m]*g
def fin(x,ms=8): 
    n=min(len(x)//2,int(ms*SR/1000)); x=x.copy(); x[-n:]*=np.linspace(1,0,n); x[:32]*=np.linspace(0,1,32); return x
def norm(x,p=.8): return x*(p/max(1e-9,np.abs(x).max()))
def rms(x,r): return x*(r/np.sqrt((x**2).mean()+1e-12))
def w(n,x,ext='.wav'): 
    x=np.clip(x,-1,1); sf.write(f'{OUT}/{n}{ext}',x,SR,subtype='PCM_16')
def bucle(x,cf=1.5):
    n=int(cf*SR); a=x[:-n].copy(); t=np.linspace(0,1,n); a[:n]=a[:n]*np.sqrt(t)+x[-n:]*np.sqrt(1-t); return a
def lento(n,f,s=None): # ruido lento 0..1
    k=max(4,int(n/SR*f)+4); p=rng.random(k); x=np.linspace(0,k-2,n); i=x.astype(int); t=x-i; t=t*t*(3-2*t); return p[i]*(1-t)+p[i+1]*t
def ir(seg,brillo=5000,dens=1.):
    n=int(seg*SR); r=ruido(n)*np.exp(-np.arange(n)/SR*6.9/seg); return lp(r,brillo)/40

# ---------------- voces ----------------
def tts(txt,vel=1.0,rs=.667):
    import sherpa_onnx
    d=f'{SRC}/ald/vits-piper-es_MX-ald-medium/'
    if not hasattr(tts,'m') or tts.k!=(rs,):
        v=sherpa_onnx.OfflineTtsVitsModelConfig(model=d+'es_MX-ald-medium.onnx',tokens=d+'tokens.txt',data_dir=d+'espeak-ng-data',noise_scale=rs,noise_scale_w=.8)
        tts.m=sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(vits=v,num_threads=2))); tts.k=(rs,)
    a=tts.m.generate(txt,speed=vel); x=np.array(a.samples); return resample_poly(x,SR,a.sample_rate)
def susurro(x,mezcla=0.,orden=44,brillo=1.):
    """convierte voz en susurro: LPC por cuadros, excitacion de ruido"""
    N=1024;H=256; win=np.hanning(N); y=np.zeros(len(x)+N); x=np.concatenate([x,np.zeros(N)]); pre=lfilter([1,-.95],[1],x)
    for i in range(0,len(x)-N,H):
        f=pre[i:i+N]*win; r=np.correlate(f,f,'full')[N-1:N+orden]; 
        if r[0]<1e-7: continue
        r[0]*=1.0005; a=np.zeros(orden+1); a[0]=1; e=r[0]
        for k in range(1,orden+1):
            q=-(r[k]+np.dot(a[1:k],r[k-1:0:-1]))/e; b=a.copy(); a[1:k]=b[1:k]+q*b[k-1:0:-1]; a[k]=q; e*=1-q*q
        y[i:i+N]+=lfilter([np.sqrt(max(e,0)/N*2.6)],a,ruido(N))*win
    y=lfilter([1],[1,-.55*brillo],y)[:len(x)-N]; return y+mezcla*x[:len(y)]
def pausa(s): return np.zeros(int(s*SR))
def temblor(x,f=7,p=.35): return x*(1-p+p*2*lento(len(x),f))
def cuarto(x,m=.12,seg=.35): 
    q=fftconvolve(np.concatenate([x,pausa(seg)]),ir(seg,3500)); y=np.concatenate([x,pausa(seg)]); return y+m*rms(q[:len(y)],np.sqrt((x**2).mean()))
def aliento(d,f=900,q=1.,sub=0.):
    n=int(d*SR); t=np.linspace(0,1,n); e=np.sin(np.pi*t**.6)**1.5; r=ruido(n); y=bp(r,f*.55,f*1.6)+.5*bp(r,f*2.1,f*3.4)+.18*hp(r,5000)
    if sub: y+=sub*lp(np.sign(np.sin(np.cumsum(2*np.pi*(38+14*lento(n,9))/SR)))*lento(n,14),700)*.8
    return y*e*(.7+.3*lento(n,12))
def voces():
    a=tts('Este pinche cabrón está hablando mamadas.',.95); a=hp(lp(a,7000),110); w('voz_mamadas',norm(cuarto(a,.06),.75))
    s=lambda t,v=.9,m=.05,r=.94: pitch(susurro(tts(t,v),m),r)
    j=np.concatenate([aliento(.5,1100)*.05,s('Me están buscando.',.88,.10),pausa(.35),aliento(.45,1300)*.06,pausa(.15),s('Me quieren encontrar.',.86,.10),pausa(.3),aliento(.6,1000)*.05])
    w('voz_joven_1',norm(cuarto(temblor(hp(j,140),8,.3),.10),.8))
    b=tts('¡También van a venir por ti!',.98); b=pitch(b,1.05); q=susurro(b,.75); q=np.tanh(q/np.abs(q).max()*3.2)
    w('voz_joven_2',norm(cuarto(hp(q,130),.10),.9))
    h=s('Hermano.',.72,.0,.9); w('voz_susurro_hermano',norm(cuarto(hp(np.concatenate([aliento(.35,1200)*.04,h,aliento(.5,900)*.05]),130),.10,.5),.8))
    h=s('Hermano.',.62,.03,.8); w('voz_susurro_hermano2',norm(cuarto(hp(h,110),.12,.6),.8))
    f=s('También vinieron por ti.',.74,.07,.92); w('voz_final',norm(cuarto(hp(np.concatenate([aliento(.5,1100)*.05,f]),120),.05,.2),.85))

# ---------------- piano viejo ----------------
def sal(n): return cargar(f'{SRC}/sal/{n}.mp3')
def viejo(x,det=(-13,8,21),lpf=3400,wow=.0016):
    n=len(x); t=np.arange(n)/SR; y=np.zeros(n)
    for k,c in enumerate(det):
        r=2**(c/1200); ph=np.cumsum(r*(1+wow*np.sin(2*np.pi*(.7+.23*k)*t+k*2))); y+=np.interp(ph,np.arange(n),x,right=0)*(1,.8,.55)[k]
    caja=bp(y,170,260)*.5+bp(y,480,640)*.35; y=lp(y,lpf)+caja; y+=lp(ruido(n),900)*.004*np.exp(-t*3); return y
def piano():
    notas=[('A1',0,5.5),('C3',-1,5),('Ds3',0,5),('Fs3',-1,4.5),('C4',0,4.5),('A4',-2,4)]
    for i,(n,s,d) in enumerate(notas):
        x=viejo(pitch(sal(n),2**(s/12))[:int(d*SR)]); x*=np.linspace(1,0,len(x))**.6; w(f'piano_nota_{i+1}',norm(cuarto(x,.18,1.2),.75))
    N=int(8*SR); g=np.zeros(N)
    for n,s,a in [('A0',0,1.3),('A0',1,1.2),('C1',0,1.1),('Ds1',1,1),('Fs1',0,.8),('C2',1,.7),('Fs2',0,.55),('C3',1,.4),('Fs3',0,.28),('A3',1,.2)]:
        x=viejo(pitch(sal(n),2**(s/12)),(-22,11,37),5200); sumar(g,x,rng.random()*.012,a)
    t=np.arange(N)/SR; g=np.tanh(g/np.abs(g).max()*3.4); golpe=np.sin(2*np.pi*np.cumsum(34+60*np.exp(-t*22))/SR)*np.exp(-t*3.2)*.8
    sumar(g,lp(cc0('impact-sounds/impactWood_heavy_000'),1200),0,.8); g=g+golpe; g=g*np.exp(-t*.42); r=fftconvolve(g,ir(3.5,2600))[:N]; g=g+rms(r,np.sqrt((g**2).mean()))*.5
    w('piano_golpe',norm(np.tanh(g*1.1)*np.minimum(1,(8-t)/1.5),.95))

# ---------------- pisadas: 5 superficies x 6 ----------------
def granos(d,n,f0,f1,dec,amp=1.,env=None):
    N=int(d*SR); y=np.zeros(N)
    for _ in range(n):
        u=rng.beta(1.6,2.6) if env is None else env(); m=int(rng.uniform(.4,1)*dec*SR); f=np.exp(rng.uniform(np.log(f0),np.log(f1))); t=np.arange(m)/SR
        g=(np.sin(2*np.pi*f*t+rng.random()*6)*.6+ruido(m)*.5)*np.exp(-t/dec*5)*rng.random()**2; sumar(y,g,u*d*.85,amp)
    return y
def dos(p=.38,s=.09): return lambda: float(np.clip((rng.normal(.10,.05) if rng.random()<.55 else rng.normal(p,s)),0,.95))
def golpe(f,dec,d=.25): t=np.arange(int(d*SR))/SR; return np.sin(2*np.pi*np.cumsum(f*(1+.8*np.exp(-t*60)))/SR)*np.exp(-t/dec)
def pisadas():
    im='impact-sounds/footstep_'
    for i in range(6):
        k=f'_00{i%5}'; r=rng.uniform(.88,1.12)
        def base(d): return np.zeros(int(d*SR))
        y=base(.55); sumar(y,golpe(75*r,.03),0,.35); sumar(y,hp(pitch(cc0(im+'snow'+k),r*.9),200),0,.55); sumar(y,granos(.42,150,1400,7000,.006,.55,dos()),0); sumar(y,granos(.4,34,700,2400,.012,.5,dos()),0); w(f'paso_ripio_{i}',norm(fin(y),.75))
        y=base(.42); sumar(y,golpe(68*r,.04),0,.7); sumar(y,lp(pitch(cc0(im+'carpet'+k),r*.85),2600),0,.9); sumar(y,granos(.3,40,1800,6000,.004,.22,dos()),0); w(f'paso_tierra_{i}',norm(fin(y),.6))
        y=base(.42); sumar(y,golpe(95*r,.018),0,.3); sumar(y,hp(pitch(cc0(im+'concrete'+k),r*.92),70),0,.9); sumar(y,granos(.32,26,2500,7500,.004,.35,dos(.45,.12)),0); sumar(y,bp(ruido(int(.12*SR))*np.hanning(int(.12*SR)),1800,5200),.09,.05); w(f'paso_roca_{i}',norm(fin(y),.65))
        y=base(.62); sumar(y,golpe(62*r,.04),0,.4); L=pitch(cc0(f'opengameart/leaves-{[1,3,5,1,3,2][i]}'),r)[:int(.5*SR)]; sumar(y,fin(L,60),0,.55); sumar(y,hp(pitch(cc0(im+'grass'+k),r),150)[:int(.55*SR)],0,.5); sumar(y,granos(.5,120,2600,9500,.0035,.6,dos(.45,.14)),0); w(f'paso_hojas_{i}',norm(fin(y,40),.7))
        y=base(.8); sumar(y,golpe(105*r,.05),0,.55); sumar(y,golpe(168*r,.035),.004,.3); sumar(y,hp(pitch(cc0(im+'wood'+k),r*.85),50),0,.9); sumar(y,hp(pitch(cc0(f'impact-sounds/impactPlank_medium_00{i%5}'),r*.8),60),.01,.4)
        if i%2==0: sumar(y,pitch(cc0(f'rpg-audio/creak{1+i//2}'),rng.uniform(.6,.85)),.12,.4)
        w(f'paso_madera_{i}',norm(fin(y,40),.8))

# ---------------- ambiente ----------------
def ambiente():
    n=int(15.5*SR)
    for v,(a,b) in enumerate([(180,900),(320,1700)]):
        r=ruido(n); e=.55+.45*lento(n,.6); y=bp(r,a,b,1)*e+.35*bp(r,b,b*3.2,1)*e**2+.25*lp(r,160)*lento(n,.4)
        z=cc0('opengameart/wind-4'); z=np.concatenate([z,z])[:n]; y=rms(y,.12)+.35*rms(lp(z,1800),.1); w(f'viento_{v+1}',norm(bucle(y,2.),.6))
    # rafaga en hojas finas (agudo)
    r=ruido(n); w('hojas_viento',norm(bucle(rms(bp(r,2200,7500,1)*(.3+.7*lento(n,1.6))*(.6+.4*lento(n,9)),.1),2.),.5))
    for i in (1,2,3): x=lp(cc0(f'freesound/owl-{i}'),2600); w(f'lechuza_{i}',norm(fin(cuarto(x,.4,1.2),200),.6))
    # perros lejanos en el pueblo
    for v in range(3):
        y=np.zeros(int(7*SR)); t=.1; d=rng.permutation(5)[:2]+1
        while t<5.4: 
            sumar(y,pitch(cc0(f'opengameart/dog-{d[int(rng.random()<.35)]}'),rng.uniform(.85,1.05)),t,rng.uniform(.6,1)); t+=rng.choice([.38,.45,.55,1.3,1.7])*rng.uniform(.9,1.15)
        y=lp(y,1300); e=np.zeros_like(y); [sumar(e,y,q,g) for q,g in ((.31,.4),(.55,.25),(.92,.15))]; w(f'perros_{v+1}',norm(fin(y+lp(e,800)+.4*fftconvolve(y,ir(2.2,1200))[:len(y)],300),.5))
    # teros
    def tero(d,f0,f1):
        m=int(d*SR); t=np.linspace(0,1,m); f=f0+(f1-f0)*np.sin(np.pi*np.minimum(1,t*1.15))**.8; ph=np.cumsum(2*np.pi*f/SR); y=sum(np.sin(ph*k+k)*g for k,g in ((1,.5),(2,1),(3,.7),(4,.45),(5,.3),(6,.15)))
        return np.tanh((y+.25*ruido(m)*np.abs(np.sin(ph*.5)))*1.2)*np.sin(np.pi*t**.7)**.7
    for v in range(2):
        y=np.zeros(int(3.6*SR))
        for b in range(3):
            t=b*.07; dt=rng.uniform(.17,.23); p=rng.uniform(.9,1.12); amp=rng.uniform(.5,1)
            while t<2.9: sumar(y,tero(rng.uniform(.10,.15),1050*p,1750*p*rng.uniform(.95,1.05)),t,amp*rng.uniform(.6,1)*(1 if t<1.7 else .6)); t+=dt*rng.uniform(.85,1.4)
        fl=sum(1 for _ in ()); al=cc0('opengameart/wing_flap-2'); [sumar(y,al,q,.8) for q in np.arange(.05,2,.13)]; w(f'teros_{v+1}',norm(fin(hp(y,300)+.25*rms(fftconvolve(y,ir(1.2,5000))[:len(y)],.1),200),.85))
    y=np.zeros(int(2.2*SR))
    for k in range(26):
        m=int(rng.uniform(.004,.012)*SR); f=np.linspace(rng.uniform(11000,14500),rng.uniform(6500,9000),m); sumar(y,np.sin(np.cumsum(2*np.pi*f/SR))*np.hanning(m),.1+k*.072+rng.random()*.03,rng.uniform(.3,1))
    al=cc0('opengameart/wing_flap-2'); [sumar(y,pitch(al,2.2),q,.35) for q in np.arange(0,2,.085)]; w('murcielago',norm(fin(y,60),.45))
    # ramas
    for i in range(4):
        y=np.zeros(int(1.1*SR)); x=pitch(cc0(f'opengameart/twig_snap-{1+i%2}'),[.62,.55,.8,.7][i]); sumar(y,x,.02); sumar(y,golpe(140,.02),.02,.35)
        for q in range(rng.integers(1,5)): sumar(y,pitch(x,rng.uniform(1.1,1.7)),.08+rng.random()*.35,rng.uniform(.15,.4))
        w(f'rama_{i+1}',norm(fin(y,60),.9))
    for i in range(3):   # crujido de tronco que se mece
        n=int(2.2*SR); f=np.cumsum(2*np.pi*(26+22*lento(n,3))/SR); tr=(np.sin(f)>.93).astype(float); y=sum(bp(tr*(.4+ruido(n)*.6),a,a*1.25) for a in (310*(1+i*.13),720,1240*(1-i*.1),2100)); e=np.sin(np.pi*np.linspace(0,1,n))**1.4; w(f'crujido_{i+1}',norm(fin(y*e,50),.55))
    for i in range(3): x=pitch(cc0(f'opengameart/leaves-{[2,4,5][i]}'),.85); w(f'matorral_{i+1}',norm(fin(x,60),.7))
    for i in range(4): x=cc0(f'rpg-audio/cloth{i+1}'); w(f'ropa_{i+1}',norm(fin(hp(x,120),20),.5))
    for i in range(4):   # tintineo del farol
        n=int(.5*SR); t=np.arange(n)/SR; y=sum(np.sin(2*np.pi*f*rng.uniform(.96,1.04)*t)*np.exp(-t*d)*a for f,d,a in ((1840,16,.6),(2730,20,.7),(4120,26,.5),(5870,34,.35),(7900,45,.2))); sumar(y,hp(cc0('rpg-audio/metalClick'),1500),0,.35); w(f'farol_{i+1}',norm(fin(y,30),.4))
    for i in range(2): n=int(.35*SR); t=np.linspace(0,1,n); f=1500+500*np.sin(t*3+i)+rng.uniform(-80,80); y=np.sin(np.cumsum(2*np.pi*f/SR))*np.sin(np.pi*t)**2*(.5+.5*np.sign(np.sin(2*np.pi*70*t)))*.5; w(f'farol_chillido_{i+1}',norm(bp(y,1200,4500),.25))
    f=cc0('opengameart/campfire-1'); w('fuego',norm(bucle(hp(f,60)+.5*lp(ruido(len(f)),420)*.05*(.6+.4*lento(len(f),4)),1.),.7))
    w('camara',norm(hp(cc0('opengameart/camera-2'),200),.5)); w('fosforo',norm(fin(cc0('freesound/matchstick-1'),50),.7)); w('puerta_abre',norm(cc0('rpg-audio/doorOpen_1'),.7)); w('puerta_cierra',norm(cc0('rpg-audio/doorClose_3'),.8))
    w('lata',norm(cc0('rpg-audio/metalPot2'),.6)); w('papel',norm(cc0('opengameart/paper-2'),.5)); w('corazon',norm(cc0('opengameart/heartbeat-1'),.8)); w('susto_aire',norm(fin(cc0('freesound/gasp-2'),20),.5))
    # vibrador del celular
    n=int(1.3*SR); t=np.arange(n)/SR; e=((t%.65)<.4).astype(float); e=lp(e,40); y=(np.sin(2*np.pi*168*t)+.4*np.sin(2*np.pi*336*t+1)+.25*np.sin(2*np.pi*504*t))*e; w('vibra',norm(np.tanh(y*1.4)+.15*hp(ruido(n),2500)*e*np.sin(2*np.pi*168*t).clip(0),.55))
    # respiraciones
    for i in range(3):
        a=np.concatenate([aliento(.62,1500)*.5,pausa(.12),aliento(.75,850)*.9]); w(f'jadeo_{i+1}',norm(fin(a,30),.45))
    for i in range(2):
        a=np.concatenate([aliento(1.25,1300)*.35,pausa(.25),aliento(1.7,720)*.6]); w(f'respira_{i+1}',norm(fin(a,30),.3))
    for i in range(3): a=np.concatenate([aliento(.8,520,sub=.5)*.5,pausa(.1),aliento(1.5,430+60*i,sub=1.2)]); w(f'nuca_{i+1}',norm(fin(hp(a,70),40),.8))
    # galope en cuatro patas
    y=np.zeros(int(3.2*SR)); t=.02
    while t<2.9:
        for o,g in ((0,1),(.06,.8),(.17,.9),(.22,.7)): sumar(y,golpe(rng.uniform(80,120),.05),t+o,.7*g); sumar(y,pitch(cc0('impact-sounds/footstep_wood_00%d'%rng.integers(5)),rng.uniform(.6,.8)),t+o,g); 
        sumar(y,cc0('rpg-audio/creak%d'%rng.integers(1,4)),t+.1,.18); t+=.37
    w('galope',norm(fin(y,80),.95))
    y=np.concatenate([aliento(.22,1200,sub=.4)*(1 if k%2 else .6) for k in range(12)]); w('joven_jadeo',norm(y,.7))
    # auto
    n=int(1.7*SR); t=np.arange(n)/SR; f=8.2+1.2*np.sin(t*5); ph=np.cumsum(2*np.pi*f/SR); y=lp(np.sign(np.sin(ph*11))*.35+ruido(n)*.5,900)*(.45+.55*np.sin(ph)**2)+.25*np.sin(np.cumsum(2*np.pi*(420+60*np.sin(ph))/SR)); w('arranque_falla',norm(fin(y*np.minimum(1,t*30)*np.exp(-np.maximum(0,t-1.35)*12),100),.7))
    x=cc0('opengameart/car_start-1'); w('arranque',norm(fin(x,300),.8))
    n=int(4*SR); t=np.arange(n)/SR; ph=2*np.pi*27*t; y=sum(np.sin(ph*k+k*k)*a for k,a in ((1,1),(2,.8),(3,.5),(4,.45),(6,.3),(8,.2),(12,.1)))*(.85+.15*np.sin(2*np.pi*13.5*t)); y=np.tanh(y)+.25*bp(ruido(n),200,1800)*(.6+.4*np.sin(ph)); w('motor',norm(bucle(y,.5),.5))
    m=int(2.4*SR); y=np.tile(y,2)[:m]; t=np.arange(m)/SR; r=np.where(t<1.1,1,np.maximum(.15,1-(t-1.1)*1.5)); y=np.interp(np.cumsum(r),np.arange(m),y)*np.where(t<1.1,1,np.exp(-(t-1.1)*5)); w('motor_apaga',norm(fin(y,100),.55))
    n=int(1.*SR); t=np.arange(n)/SR; y=np.tanh(3*(np.sin(2*np.pi*415*t)+np.sin(2*np.pi*523*t)))*(t<.52)*np.minimum(1,t*200); w('alarma',norm(bp(lp(y,40+3400),250,3600),.8))
    # antorcha
    r=ruido(int(4.5*SR)); w('antorcha',norm(bucle(bp(r,90,700,1)*(.35+.65*lento(len(r),11))+.15*hp(r,3000)*(lento(len(r),30)>.86),.5),.6))
    # rumor del pueblo y golpe grave de apagon
    n=int(1.6*SR); t=np.arange(n)/SR; y=np.sin(2*np.pi*np.cumsum(52*np.exp(-t*.9))/SR)*np.exp(-t*2.6)+.3*lp(ruido(n),300)*np.exp(-t*9); w('apagon',norm(fin(y,100),.8))

for f in (voces,piano,pisadas,ambiente): f(); print(f.__name__,flush=True)
