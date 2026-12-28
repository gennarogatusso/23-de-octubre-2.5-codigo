# Nubes repetibles y luna. Uso: python3 generar_cielo.py <luna.jpg> <stars.6.json> <carpeta public>
import sys,json,numpy as np,cv2
from scipy.ndimage import distance_transform_edt
rng=np.random.default_rng(23); N=1024; PUB=sys.argv[3]
def fbm(b,f0=1,alarg=1.):
    k=np.fft.fftfreq(N)*N; kx,ky=np.meshgrid(k,k*alarg); r=np.hypot(kx,ky); a=np.where(r>=f0,1/np.maximum(r,1)**b,0); x=np.fft.ifft2(np.fft.fft2(rng.standard_normal((N,N)))*a).real; return x
def nz(x): lo,hi=np.percentile(x,[.5,99.5]); return np.clip((x-lo)/(hi-lo),0,1)
def worley(n):
    p=rng.random((n,2))*N; m=np.ones((N*3,N*3),bool)
    for dx in range(3):
        for dy in range(3): m[(p[:,1]+dy*N).astype(int),(p[:,0]+dx*N).astype(int)]=False
    d=distance_transform_edt(m)[N:2*N,N:2*N]; return 1-nz(d)
# cumulos: base suave + coliflor
R=nz(fbm(1.9,2)*1.0/np.std(fbm(1.9,2))+.55*nz(worley(90))*2+.35*nz(worley(420))*2); G=nz(.5*worley(1500)+.5*worley(5000)+.6*nz(fbm(1.4,14)))
def warp(x,a,b): 
    u=(nz(fbm(2.4,2))-.5)*a; v=(nz(fbm(2.4,2))-.5)*b; yy,xx=np.mgrid[0:N,0:N].astype(np.float32); return cv2.remap(np.pad(x,((0,1),(0,1)),mode='wrap').astype(np.float32),((xx+u)%N).astype(np.float32),((yy+v)%N).astype(np.float32),cv2.INTER_LINEAR)
B=warp(nz(fbm(1.7,2,5.)),90,220); B=nz(B*.7+.3*warp(nz(fbm(1.3,10,8.)),60,160))
R=warp(R,60,60); cv2.imwrite(PUB+'/texturas/nubes.png',(np.dstack([B,G,R])*255).astype(np.uint8))
l=cv2.imread(sys.argv[1]); print(l.shape); s=json.load(open(sys.argv[2])); F=s['features']; print(len(F),F[0])
o=[]
for f in F:
    ra,de=f['geometry']['coordinates']; m=f['properties']['mag']; bv=f['properties'].get('bv'); bv=float(bv) if bv not in(None,'') else .5; o+= [round(ra%360*182),round((de+90)*364),round((m+2)*100),round((bv+.4)*100)]
open(PUB+'/mallas/estrellas.bin','wb').write(np.clip(np.array(o),0,65535).astype(np.uint16).tobytes()); print(len(o)//4)
# disco de la cara visible, como se ve desde el hemisferio sur (patas para arriba)
L=l.astype(np.float32); g=cv2.GaussianBlur(L,(0,0),2.2)*.72+L*.28; n=384; yy,xx=np.mgrid[0:n,0:n]; x=(xx+.5)/n*2-1; y=1-(yy+.5)/n*2; r2=x*x+y*y; z=np.sqrt(np.clip(1-r2,0,1)); lat=np.arcsin(np.clip(y,-1,1)); lon=np.arctan2(x,z); u=((lon/(2*np.pi)+.5)*1024).astype(np.float32); v=((.5-lat/np.pi)*512).astype(np.float32)
d=cv2.remap(g,u,v,cv2.INTER_LINEAR); d=np.clip((d-95)/(190-95),0.16,1.1)**1.05; d=d*235; d[r2>1.02]=0; cv2.imwrite(PUB+'/texturas/luna.jpg',cv2.rotate(np.clip(d,0,255).astype(np.uint8),cv2.ROTATE_180),[1,92])
