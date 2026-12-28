# celda (0,1) del atlas de follaje: rama de caña colihue; y sonidos de lluvia y trueno
import cv2,numpy as np,math,soundfile as sf
P=__import__('sys').argv[1].rstrip('/')+'/'; c=cv2.imread(P+'texturas/follaje_c.jpg'); n=cv2.imread(P+'texturas/follaje_n.jpg'); S=c.shape[0]//4; rng=np.random.default_rng(3); print(c.shape,n[S//2,S*2+S//2])
C=np.zeros((S,S,3),np.float32); A=np.zeros((S,S),np.float32); NX=np.full((S,S),128,np.float32); NY=np.full((S,S),128,np.float32); C[:]=(52,105,70)
yy,xx=np.mgrid[0:S,0:S].astype(np.float32)
def hoja(x,y,a,L,w,tono):
    dx,dy=math.cos(a),-math.sin(a); u=((xx-x)*dx+(yy-y)*dy)/L; v=-(xx-x)*dy+(yy-y)*dx; v=v-np.clip(u,0,1)**2*L*.10*math.copysign(1,math.cos(a)); an=w*np.clip(np.sin(np.clip(u,0,1)**.62*math.pi),0,1)*(1-.25*u); m=np.clip((an-np.abs(v))/1.6+.5,0,1)*((u>0)&(u<1)); t=np.clip(v/np.maximum(an,1),-1,1); col=np.array(tono,np.float32)*(1+.12*np.sin(v*1.1)[...,None])*(1-.22*np.abs(t)[...,None])*(.9+.2*u[...,None]); col+=np.exp(-(v/2.2)**2)[...,None]*28
    k=m[...,None]; C[:]=C*(1-k)+col*k; A[:]=np.maximum(A,m); nn=t*52; NX[:]=NX*(1-m)+(128-dy*nn)*m; NY[:]=NY*(1-m)+(128-dx*nn)*m
def tallo(x0,y0,x1,y1,w): cv2.line(C,(int(x0),int(y0)),(int(x1),int(y1)),(70,140,150),int(w),cv2.LINE_AA); cv2.line(A,(int(x0),int(y0)),(int(x1),int(y1)),1,int(w),cv2.LINE_AA)
pts=[(S*.5+math.sin(t*2.2)*S*.05,S*(.995-t*.86)) for t in np.linspace(0,1,12)]
for a,b,i in zip(pts,pts[1:],range(12)): tallo(*a,*b,9-i*.5)
for i in range(1,12):
    x,y=pts[i]
    for s in (-1,1):
        for q in range(2):
            a=math.pi/2-s*(rng.uniform(.35,1.05)+q*.28); g=rng.uniform(.75,1.15); tono=(40*g,112*g,74*g) if rng.random()>.14 else (60*g,140*g,150*g); hoja(x,y,a,S*rng.uniform(.22,.36)*(1-.025*i),S*rng.uniform(.013,.019),tono)
hoja(*pts[-1],math.pi/2+.1,S*.13,S*.014,(42,118,80))
y0,x0=S,0; c[y0:y0+S,x0:x0+S]=C.clip(0,255); n[y0:y0+S,x0:x0+S]=np.dstack([NY,A*255,NX]).clip(0,255); cv2.imwrite(P+'texturas/follaje_c.jpg',c,[1,92]); cv2.imwrite(P+'texturas/follaje_n.jpg',n,[1,93]); cv2.imwrite('/tmp/v.jpg',cv2.resize((C*A[...,None]).clip(0,255).astype(np.uint8),(400,400)))
from scipy.signal import butter,sosfilt
SR=44100; d=9; N=SR*(d+1); f=lambda x,a,b:sosfilt(butter(2,[a,b],'band',fs=SR,output='sos'),x); X=[]
for ch in range(2):
    x=f(rng.standard_normal(N),700,9000)*.20+f(rng.standard_normal(N),180,900)*.16
    for i in range(2600): t=rng.integers(0,N-900); m=int(rng.uniform(60,420)); fr=rng.uniform(900,5200); e=np.exp(-np.arange(m)/rng.uniform(25,110)); x[t:t+m]+=np.sin(2*np.pi*fr*np.arange(m)/SR)*e*rng.uniform(.02,.22)**1.4
    h=SR; r=np.linspace(0,1,h); y=x[:N-h].copy(); y[:h]=y[:h]*np.sqrt(r)+x[N-h:]*np.sqrt(1-r); X.append(y)
X=np.array(X).T; sf.write(P+'audio/lluvia.ogg',X/np.abs(X).max()*.7,SR)
N=SR*7; t=np.arange(N)/SR; b=rng.standard_normal(N); e=np.zeros(N)
for t0,a,q in ((.0,1,.5),(.35,.8,.9),(1.1,.6,1.3),(2.0,.35,1.6)): e+=a*np.clip((t-t0)/.06,0,1)*np.exp(-np.maximum(0,t-t0)/q)
y=sosfilt(butter(3,130,fs=SR,output='sos'),b)*3*e+sosfilt(butter(2,[90,520],'band',fs=SR,output='sos'),b)*e**2*.7; y*=1+.5*np.sin(t*11+3*np.sin(t*2.3)); sf.write(P+'audio/trueno.ogg',y/np.abs(y).max()*.85,SR)
