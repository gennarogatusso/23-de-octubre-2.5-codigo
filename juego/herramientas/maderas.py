"""Tablas rusticas: arma una textura de 8 tablas parejas (una por columna) con maderas fotografiadas de Poly Haven (CC0), y la corteza del arrayan. Uso: maderas.py <dl/wd> <dl/tex_v2>"""
import sys,numpy as np,cv2; W,O=sys.argv[1:3]; S=2048
def lee(n,t): return cv2.imread(f'{W}/{n}/2k/{n}_{t}_2k.jpg')
def girar(im,nor=False): # beta horizontal -> vertical
    r=cv2.rotate(im,cv2.ROTATE_90_CLOCKWISE)
    if nor: # x'=-y.. la normal gira con la foto
        b,g,q=cv2.split(r); return cv2.merge([b,255-q,g]) if True else r
    return r
def bordes(im,n): # columnas oscuras que separan tablas
    g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype(np.float32); m=g.mean(0); m=m-cv2.blur(m[None],(181,1))[0]; L=[]
    for _ in range(n):
        i=int(np.argmin(m)); L.append(i); m[max(0,i-110):i+110]=99
    return sorted(L)
T=[]
for n,gi,k in (('brown_planks_07',1,5),('brown_planks_09',1,8),('old_planks_02',0,7)):
    d,nn,r,a=lee(n,'diff'),lee(n,'nor_gl'),lee(n,'rough'),lee(n,'ao')
    if gi: d,r,a=(girar(x) for x in (d,r,a)); nn=girar(nn,True)
    B=bordes(d,k); print(n,B)
    for x0,x1 in zip(B,B[1:]):
        w=x1-x0
        if w<150: continue
        m=int(w*.055)+4; T.append((n,w,[cv2.resize(x[:,x0+m:x1-m],(S//8,S),interpolation=cv2.INTER_AREA) for x in (d,nn,r,a)]))
print([(t[0],t[1]) for t in T]); eli=[]
for n,k in (('brown_planks_07',3),('brown_planks_09',3),('old_planks_02',2)): eli+=[t for t in T if t[0]==n][:k]
eli=[eli[i] for i in (0,3,6,1,4,7,2,5)]; C=[];N=[]
for n,w,(d,nn,r,a) in eli:
    d=d.astype(np.float32); g=d.mean((0,1)); d=d/g*np.array([98,108,118.])*{'brown_planks_07':1.05,'brown_planks_09':1.,'old_planks_02':.86}[n]; q=np.linspace(-1,1,S//8); so=1-.42*np.abs(q)**14 # canto gastado y oscuro
    C.append(d*(.35+.65*a.astype(np.float32)/255)*so[None,:,None]); f=np.dstack([r[...,0],nn[...,1],nn[...,2]]); N.append(f)
cv2.imwrite(O+'/tabla_c.jpg',np.clip(np.hstack(C),0,255).astype(np.uint8),[1,93]); cv2.imwrite(O+'/tabla_n.jpg',np.hstack(N),[1,93])
# arrayan: placas claras sobre corteza canela
d=lee('japanese_sycamore','diff').astype(np.float32)/255; g=d@np.array([.11,.59,.3],np.float32); g=(g-g.mean())/g.std(); can=np.array([.105,.235,.52],np.float32); osc=np.array([.05,.105,.25],np.float32); cla=np.array([.42,.55,.70],np.float32)
t=np.clip((g+1.6)/1.7,0,1)[...,None]; c=osc*(1-t)+can*t; p=np.clip((g-1.05)/.5,0,1)[...,None]; c=c*(1-p)+cla*p; H,An=c.shape[:2]; a=lee('japanese_sycamore','ao'); a=a.astype(np.float32)/255 if a is not None else 1.
nn=lee('japanese_sycamore','nor_gl'); r=lee('japanese_sycamore','rough'); z=lambda x: cv2.resize(x,(1024,2048),interpolation=cv2.INTER_AREA); cv2.imwrite(O+'/arrayan_c.jpg',np.clip(z(c)*255,0,255).astype(np.uint8),[1,92]); cv2.imwrite(O+'/arrayan_n.jpg',z(np.dstack([r[...,0],nn[...,1],nn[...,2]])),[1,92])
v=np.hstack([cv2.resize(cv2.imread(O+f'/{q}.jpg'),(480,480)) for q in ('tabla_c','tabla_n','arrayan_c','arrayan_n')]); cv2.imwrite('/tmp/v.jpg',v)
