"""Version del navegador: junta mallas y audio (en MP3) en pocos archivos y las texturas en laminas JPG. Uso: paquetes_web.py <public> <salida>"""
import os,sys,json,subprocess,glob,cv2,numpy as np
from concurrent.futures import ThreadPoolExecutor
P,O=sys.argv[1:3]; MINI=len(sys.argv)>3; F=[]; T='/tmp/mp3'; os.makedirs(T,exist_ok=True)
def mp3(f):
    o=T+'/'+os.path.basename(f)+'.mp3'; subprocess.run(['ffmpeg','-v','error','-y','-i',f,'-c:a','libmp3lame','-b:a','80k' if MINI else '112k',o],check=True); return ('audio/'+os.path.basename(f),o)
with ThreadPoolExecutor(2) as e: F+=list(e.map(mp3,sorted(glob.glob(P+'/audio/*'))))
F+=[('mallas/'+os.path.basename(f),f) for f in sorted(glob.glob(P+'/mallas/*'))]; D=[]; c=[]; t=0
def cierra():
    global c,t
    n=f'datos{len(D)}.bin'; i=[]; o=0
    with open(f'{O}/{n}','wb') as w:
        for k,f in c: b=open(f,'rb').read(); w.write(b); i.append([k,o,len(b)]); o+=len(b)
    D.append({'f':n,'t':o,'i':i}); c=[]; t=0
for k,f in F:
    s=os.path.getsize(f)
    if t+s>18e6: cierra()
    c.append((k,f)); t+=s
cierra(); G=('follaje_c','follaje_n','tormenta','pueblo'); I=[]
for f in sorted(glob.glob(P+'/texturas/*')):
    n=os.path.basename(f); im=cv2.imread(f); m=max(im.shape[:2]); M=(2048 if n.split('.')[0] in G else 1024) if not MINI else 2048 if n.split('.')[0] in ('follaje_c','follaje_n','tormenta') else 1024 if n.split('.')[0][:-2] in ('sendero','bosque','treboles','corteza','musgo','agujas','pastizal','muerta','trebol','helecho','mano','linterna','risco2','risco3','muelle','postes','choza','techo','auto','rm1') or n[:6]=='pueblo' else 512
    if m>M: im=cv2.resize(im,None,fx=M/m,fy=M/m,interpolation=cv2.INTER_AREA)
    I.append((n,im))
I.sort(key=lambda q:(-q[1].shape[0],-q[1].shape[1])); S=4096; L=[]; hoja=None
def nueva(): 
    global hoja; hoja={'im':np.zeros((S,S,3),np.uint8),'i':[],'x':0,'y':0,'h':0}; L.append(hoja)
nueva()
for n,im in I:
    h,w=im.shape[:2]
    if hoja['x']+w>S: hoja['x']=0; hoja['y']+=hoja['h']; hoja['h']=0
    if hoja['y']+h>S: nueva()
    x,y=hoja['x'],hoja['y']; hoja['im'][y:y+h,x:x+w]=im; hoja['i'].append(['texturas/'+n,x,y,w,h]); hoja['x']+=w; hoja['h']=max(hoja['h'],h)
A=[]
for k,q in enumerate(L):
    H=max(i[2]+i[4] for i in q['i']); W=max(i[1]+i[3] for i in q['i']); cv2.imwrite(f'{O}/lamina{k}.jpg',q['im'][:H,:W],[1,80 if MINI else 88,cv2.IMWRITE_JPEG_SAMPLING_FACTOR,cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444]); A.append({'f':f'lamina{k}.jpg','i':q['i']})
json.dump({'datos':D,'laminas':A},open(f'{O}/paquetes.json','w'),separators=(',',':'))
