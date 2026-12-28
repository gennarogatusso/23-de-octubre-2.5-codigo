"""Arma los sonidos de ambiente con grabaciones reales de campo. Uso: python3 herramientas/ambiente.py <carpeta de grabaciones> public/audio
Fuentes: viento y ladera, felix.blume (Freesound 139337 y 217506, CC0); arroyo, gluckose (333987, CC0); aves, kvgarlic (156826, CC0); hojas secas, qubodup (OpenGameArt, CC0);
viento en los arboles, buho, ranas, carpintero, gotas, lluvia sobre hojas, lluvia suave, trueno y valle de noche: Moodist (licencia de contenido de Pixabay / CC0)."""
import sys,subprocess,numpy as np,soundfile as sf
from scipy.signal import butter,sosfiltfilt,fftconvolve
S,O=sys.argv[1],sys.argv[2]; SR=44100; M=S+'/m/public/sounds/'; rng=np.random.default_rng(23)
def lee(p,a=0,d=None):
    c=['ffmpeg','-v','error','-ss',str(a)]+(['-t',str(d)] if d else [])+['-i',p,'-f','f32le','-ac','1','-ar',str(SR),'-']; x=np.frombuffer(subprocess.run(c,capture_output=True).stdout,np.float32).astype(np.float64); return x-x.mean()
F=lambda x,f,t: sosfiltfilt(butter(2,f,t,fs=SR,output='sos'),x)
lp=lambda x,f:F(x,f,'low'); hp=lambda x,f:F(x,f,'high')
rms=lambda x,r:x*(r/np.sqrt((x**2).mean()))
def bucle(x,c=4.0): # cruce de igual potencia: no se nota donde empieza
    n=int(c*SR); a=x[:-n].copy(); t=np.linspace(0,1,n); a[:n]=a[:n]*np.sin(t*np.pi/2)+x[-n:]*np.cos(t*np.pi/2); return a
def parejo(x,s=5.,k=.75): # suaviza golpes de volumen largos: las rafagas las maneja el juego
    n=int(s*SR); h=max(1,n//40); e=np.sqrt(np.convolve((x**2)[::h],np.ones(40)/40,'same')+1e-9); e=np.interp(np.arange(len(x)),np.arange(len(e))*h,e); return x*(e.mean()/e)**k
def borde(x,a=.01,b=.12):
    x=x.copy(); i,j=int(a*SR),int(b*SR); x[:i]*=np.linspace(0,1,i); x[-j:]*=np.linspace(1,0,j)**1.5; return x
def g(n,x,q=4,pico=.92):
    m=np.abs(x).max(); x=x*(pico/m) if m>pico else x; sf.write('/tmp/_a.wav',x,SR); subprocess.run(['ffmpeg','-v','error','-y','-i','/tmp/_a.wav','-c:a','libvorbis','-q:a',str(q),f'{O}/{n}.ogg'],check=True); print(n,round(len(x)/SR,1),'s')
norm=lambda x,p=.7:x*(p/np.abs(x).max())
# --- lechos largos ---
a=parejo(lee(M+'nature/wind-in-trees.mp3',3,50)); g('copas',rms(bucle(lp(hp(a,140),6200)),.10))
b=parejo(lee(S+'/viento_felix1.ogg',4,64),6,.55); g('viento_abierto',rms(bucle(lp(hp(b,45),7000)),.11))
c=lee(M+'nature/howling-wind.mp3',1,54); g('silbido',rms(bucle(lp(hp(c,120),3800)),.09))
d=parejo(lee(M+'places/night-village.mp3',6,60),3,.9); g('valle',rms(bucle(lp(hp(d,60),3200)),.09),3)
r=lee(S+'/bl_stream.ogg',10,40); g('rio',rms(bucle(lp(hp(r,120),1500)),.09),3)
g('lluvia',rms(bucle(hp(lee(M+'rain/light-rain.mp3',20,44),90)),.10)); g('lluvia_hojas',rms(bucle(hp(lee(M+'rain/rain-on-leaves.mp3',1,40),160)),.08)); g('gotas',rms(bucle(hp(lee(M+'nature/droplets.mp3',1,49),180)),.05),3)
# --- sueltos ---
x=lee(M+'animals/owl.mp3'); 
for i,(t0,t1) in enumerate(((3.1,6.0),(9.4,12.9))): g(f'buho_{i+1}',norm(borde(hp(x[int(t0*SR):int(t1*SR)],180),.15,.5),.6))
def eventos(x,sep,dur,hpf,k,mx,un=2.2): # corta cada canto
    y=hp(x,hpf); h=int(.02*SR); e=np.sqrt(np.convolve(y**2,np.ones(h)/h,'same')); um=np.median(e)*un+e.max()*.05; on=np.flatnonzero(e>um); L=[]; 
    if not len(on): return L
    ini=on[0]; ant=on[0]
    for q in on[1:]:
        if q-ant>sep*SR: L.append((ini,ant)); ini=q
        ant=q
    L.append((ini,ant)); L=[(max(0,p-int(.03*SR)),min(len(y),q+int(.10*SR))) for p,q in L if dur[0]*SR<q-p<dur[1]*SR]; L.sort(key=lambda u:-np.abs(y[u[0]:u[1]]).max()); return [y[p:q] for p,q in L[:mx]][:k]
fr=eventos(lee(M+'animals/frog.mp3'),.35,(.15,3.),260,4,8); [g(f'rana_{i+1}',norm(borde(lp(v,6500)),.6)) for i,v in enumerate(fr)]
wp=eventos(lee(M+'animals/woodpecker.mp3'),.3,(.3,2.),500,3,4); [g(f'carpintero_{i+1}',norm(borde(v),.7)) for i,v in enumerate(wp)]
av=eventos(lee(S+'/bl_birds.ogg'),.28,(.25,2.6),1500,6,14,2.6); [g(f'ave_{i+1}',norm(borde(v,.03,.25),.55)) for i,v in enumerate(av)]
for i,n in enumerate((1,4,7,8,13,14)): g(f'hojarasca_{i+1}',norm(borde(hp(lee(f'{S}/rustle{n:02d}.flac'),200),.02,.2),.6))
t=lee(M+'rain/thunder.mp3'); [g(f'trueno_{i+1}',norm(borde(lp(t[int(a*SR):int(b*SR)],k),.01,2.5),.9)) for i,(a,b,k) in enumerate(((0,18,5000),(21.3,33,3500),(40.5,67,1600)))]
# --- reverberaciones: bosque (corta, difusa, sin graves) y valle (ecos largos de ladera a ladera) ---
def ir_bosque(s=1.5):
    n=int(s*SR); y=np.zeros((n,2)); t=np.arange(n)/SR
    for c in (0,1):
        v=np.zeros(n); k=rng.integers(int(.006*SR),n,5200); v[k]=rng.standard_normal(5200)/(1+k/SR*9); v+=rng.standard_normal(n)*.05; y[:,c]=hp(v,220)*np.exp(-t*6.9/1.25)
    out=y*0
    for f,(a,b) in {0:(220,1200),1:(1200,3400),2:(3400,8000)}.items():
        dec=np.exp(-t*(0,3.0,8.0)[f]); 
        for c in (0,1): out[:,c]+=F(y[:,c],[a,b],'band')*dec*(1,.8,.5)[f]
    return out
def ir_valle(s=5.):
    n=int(s*SR); y=np.zeros((n,2)); t=np.arange(n)/SR
    for d,a,an,co in ((.31,.55,.03,2600),(.74,.60,.07,1900),(1.32,.42,.12,1300),(2.15,.30,.20,900),(3.1,.18,.30,650)):
        for c in (0,1):
            m=int(an*SR*4); q=rng.standard_normal(m)*np.exp(-((np.arange(m)-m*.25)/(m*.22))**2); i=int((d+c*rng.uniform(-.03,.05))*SR); e=min(m,n-i); z=np.zeros(n); z[i:i+e]=q[:e]; z=lp(hp(z,140),co); y[:,c]+=z/np.sqrt((z**2).sum())*a
    for c in (0,1): z=lp(rng.standard_normal(n),900)*np.exp(-t*6.9/4.2)*np.clip(t/.25,0,1); y[:,c]+=z/np.sqrt((z**2).sum())*.30
    return y
for n,f in (('ir_bosque',ir_bosque),('ir_valle',ir_valle)):
    y=f(); y=y/np.sqrt((y**2).sum(0).mean())*(.55 if n=='ir_bosque' else .8); m=np.abs(y).max(); y=y*min(1,.98/m); sf.write(f'{O}/{n}.wav',y,SR,subtype='PCM_16'); print(n,y.shape)
