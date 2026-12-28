"""Pasa texturas fotograficas CC0 (Poly Haven / ambientCG) al formato del juego: <n>_c.jpg y <n>_n.jpg (R,G normal; B rugosidad).
Uso: python3 texturas_reales.py <enviropacks/asset> <texturas del juego>"""
import sys, numpy as np, cv2
A,O=sys.argv[1],sys.argv[2]; lee=lambda f:cv2.imread(f'{A}/{f}').astype(np.float32)/255
lin=lambda c:np.where(c<.04045,c/12.92,((c+.055)/1.055)**2.4); srgb=lambda c:np.where(c<.0031308,c*12.92,1.055*np.clip(c,0,1)**(1/2.4)-.055)
def signo(nor,disp): # +1 si el verde es convencion OpenGL
    d=cv2.GaussianBlur(disp[...,0],(0,0),1.5); gy=np.roll(d,-1,0)-np.roll(d,1,0); g=nor[...,1]-nor[...,1].mean(); return 1 if (gy*g).mean()>0 else -1
def luz(c): return (c*np.array([.1,.6,.3],np.float32)).sum(-1,keepdims=True)
def guarda(n,c,ao,nor,rug,s=1,k=1.,q=90):
    c=np.clip(c*np.clip(ao,.0,1)**1.0,0,1); cv2.imwrite(f'{O}/{n}_c.jpg',(srgb(c)*255+.5).clip(0,255).astype(np.uint8),[1,q]); x=(nor[...,2]*2-1)*k; y=(nor[...,1]*2-1)*k*s; m=np.maximum(1,np.sqrt(x*x+y*y)/.98); x/=m;y/=m
    cv2.imwrite(f'{O}/{n}_n.jpg',(np.dstack([np.clip(rug,0,1),y*.5+.5,x*.5+.5])*255+.5).clip(0,255).astype(np.uint8),[1,q,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]); print(n,'media',c.reshape(-1,3).mean(0)[::-1].round(3),'signo',s)
b='bark_brown_02_2k_jpg/bark_brown_02_'; nb=lee(b+'nor_2k.jpg'); s=signo(nb,lee(b+'disp_2k.jpg')); r='rock_05_2k_jpg/rock_05_'; s2=signo(lee(r+'nor_2k.jpg'),lee(r+'disp_2k.jpg')); print('signos',s,s2)
c=lin(lee(b+'diff_2k.jpg')); guarda('corteza',c*.95,lee(b+'ao_2k.jpg'),nb,lee(b+'rough_2k.jpg')[...,0],s,1.25)
f='forrest_ground_03_2k_jpg/forrest_ground_03_'; c=lin(lee(f+'diff_2k.jpg')); l=luz(c); m=l.mean(); c=np.clip(l/m,.25,2.2)**1.35*m*.52*(.35+.65*c/np.maximum(l,1e-4))*np.array([1.05,1.0,.96],np.float32); guarda('bosque',c*.95,lee(f+'AO_2k.jpg'),lee(f+'nor_2k.jpg'),lee(f+'rough_2k.jpg')[...,0],s2,1.5)
f='aerial_grass_rock_2k_jpg/aerial_grass_rock_'; c=lin(lee(f+'diff_2k.jpg')); l=luz(c); c=l+(c-l)*.80; c*=np.array([1.5,1.12,.74],np.float32); guarda('musgo',c*1.05,lee(f+'ao_2k.jpg'),lee(f+'nor_2k.jpg'),lee(f+'rough_2k.jpg')[...,0],s2,1.5)
f='mossy_rock_2k_jpg/mossy_rock_'; c=lin(lee(f+'diff_2k.jpg')); l=luz(c); c=l+(c-l)*.85; guarda('laja',c*1.05,lee(f+'ao_2k.jpg'),lee(f+'nor_2k.jpg'),lee(f+'rough_2k.jpg')[...,0]*.92,s2,1.35)
# sendero: tierra compacta fotografica con las piedritas y hojas dibujadas encima
f='sandstone_cracks_2k_jpg/sandstone_cracks_'; c=lin(lee(f+'diff_2k.jpg')); l=luz(c); t=l/l.mean(); tierra=np.array([.168,.232,.300],np.float32)*np.clip(t,.35,1.9)**1.25; import os
mio=lin(cv2.imread(f'{O}/sendero_c.jpg').astype(np.float32)/255); nm=cv2.imread(f'{O}/sendero_n.jpg').astype(np.float32)/255; bl=cv2.GaussianBlur(mio,(0,0),24); d=np.abs(mio-bl).sum(-1); w=cv2.GaussianBlur(np.clip((d-.05)*9,0,1),(0,0),1.1)[...,None]; c=tierra*(1-w)+mio*w; no=lee(f+'nor_2k.jpg'); no=np.dstack([no[...,0],(no[...,1]-.5)*s2+.5,no[...,2]]); no=no*(1-w)+np.dstack([nm[...,0]*0+1,nm[...,1],nm[...,2]])*w
if not os.path.exists('/tmp/sendero_hecho'): guarda('sendero',c,lee(f+'AO_2k.jpg'),no,lee(f+'rough_2k.jpg')[...,0]*(1-w[...,0]*.1),1,1.2); open('/tmp/sendero_hecho','w').write('1')
# roca de peñon: rock023 (ya PBR) mezclada con rock_05 para variar
f=r; c=lin(lee(f+'diff_2k.jpg')); l=luz(c); c=l*1.25+(c-l)*.45; guarda('roca2',c*1.1,lee(f+'ao_2k.jpg'),lee(f+'nor_2k.jpg'),lee(f+'rough_2k.jpg')[...,0],s2,1.4)
f='brown_planks_04_2k_jpg/brown_planks_04_'; c=lin(lee(f+'diff_2k.jpg')); guarda('pared',c,lee(f+'ao_2k.jpg'),lee(f+'nor_2k.jpg'),lee(f+'rough_2k.jpg')[...,0],s2,1.1)
