# Modelos escaneados de Poly Haven (CC0) a las mallas y texturas del juego. Uso: python3 modelos_reales.py <carpeta con modelo/2k> <public> <simpl.mjs> [solo...]
import sys,os,json,math,subprocess,shutil,numpy as np,cv2
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from scipy.ndimage import distance_transform_edt
sys.path.insert(0,os.path.dirname(sys.argv[3])); import gl
SRC,PUB,SIM=sys.argv[1:4]; solo=set(sys.argv[4:]); J='/tmp/simpl'; shutil.rmtree(J,ignore_errors=True); os.makedirs(J); cola=[]; C={}; rng=np.random.default_rng(7)
def mod(n): 
    if n not in C: C[n]=gl.cargar(f'{SRC}/{n}/2k/{n}_2k.gltf')
    return C[n]
def partes(n,filtro): return [q for q in mod(n) if filtro(q)]
def unir(L):
    o=0;V=[];N=[];U=[];I=[]
    for q in L: V.append(q['V']);N.append(q['N']);U.append(q['U']);I.append(q['I']+o); o+=len(q['V'])
    return dict(V=np.vstack(V),N=np.vstack(N),U=np.vstack(U),I=np.vstack(I))
def compacta(q,I):
    u,r=np.unique(I,return_inverse=True); return dict(V=q['V'][u],N=q['N'][u],U=q['U'][u],I=r.reshape(-1,3))
def comps(q):
    # une por posicion para no cortar en las costuras de UV
    _,inv=np.unique(q['V'].round(5),axis=0,return_inverse=True); inv=inv.ravel(); I=inv[q['I']]; n=inv.max()+1; g=coo_matrix((np.ones(len(I)*2),(np.r_[I[:,0],I[:,1]],np.r_[I[:,1],I[:,2]])),(n,n)); k,l=connected_components(g,False); return k,l[I[:,0]],l[inv]
def ralea(q,frac,esc=None):  # deja una fraccion de las hojas, un poco mas grandes
    k,lt,lv=comps(q); m=rng.random(k)<frac; esc=esc or min(2.2,frac**-.42); c=np.zeros((k,3)); w=np.bincount(lv,minlength=k)[:,None]; 
    for a in range(3): c[:,a]=np.bincount(lv,q['V'][:,a],k)/w[:,0]
    v=c[lv]+(q['V']-c[lv])*esc; return compacta(dict(V=v,N=q['N'],U=q['U']),q['I'][m[lt]])
def centrar(q,base=None,rad=None,abajo=True):
    V=q['V'].copy(); c=(V.max(0)+V.min(0))/2; V[:,0]-=c[0]; V[:,2]-=c[2]; V[:,1]-=(V[:,1].min() if abajo else 0) if base is None else base; e=1 if rad is None else rad/max(np.ptp(V[:,0]),np.ptp(V[:,2]))*2; return dict(V=V*e,N=q['N'],U=q['U'],I=q['I'])
def sale(nom,q,tris): 
    k=len(cola); cola.append((nom,q,tris)); q['V'].astype(np.float32).tofile(f'{J}/{k}.v'); q['I'].astype(np.uint32).tofile(f'{J}/{k}.i'); np.c_[q['N'],q['U']].astype(np.float32).tofile(f'{J}/{k}.a')
def fin():
    if not cola: return
    json.dump([dict(k=k,t=int(t)) for k,(_,_,t) in enumerate(cola)],open(J+'/l.json','w')); subprocess.run(['node',SIM,J],check=True)
    for k,(nom,q,t) in enumerate(cola):
        I=np.fromfile(f'{J}/{k}.o',np.uint32).reshape(-1,3); q=compacta(q,I); n=len(q['V']); c=json.dumps({'n':n,'t':len(I),'huesos':[],'uv':1}).encode(); c+=b' '*((4-len(c)%4)%4); d=np.zeros((n,4),np.uint8); d[:,1]=255; U=q['U'].copy(); U[:,1]=1-U[:,1]
        open(f'{PUB}/mallas/{nom}.bin','wb').write(np.uint32(len(c)).tobytes()+c+q['V'].astype(np.float32).tobytes()+np.c_[(q['N']*127).round().astype(np.int8),np.zeros(n,np.int8)].tobytes()+d.tobytes()+U.astype(np.float32).tobytes()+q['I'].astype(np.uint32).tobytes()); print(nom,n,len(I),np.ptp(q['V'],axis=0).round(2),flush=True)
def lee(n,t,S): 
    for p in (f'{SRC}/{n}/2k/textures/{n}_{t}_2k.jpg',): 
        if os.path.exists(p): return cv2.resize(cv2.imread(p),(S,S),interpolation=cv2.INTER_AREA)
def tex(n,out,S=1024,planta=None,tinte=(1,1,1),sat=1.,sub=''):
    b=n+sub; q=lambda t: (lambda p: cv2.resize(cv2.imread(p),(S,S),interpolation=cv2.INTER_AREA) if os.path.exists(p) else None)(f'{SRC}/{n}/2k/textures/{b}_{t}_2k.jpg'); c=q('diff').astype(np.float32); nn=q('nor_gl'); arm=q('arm'); ro=arm[...,1] if arm is not None else q('rough')[...,1]; ao=arm[...,2:3].astype(np.float32)/255 if arm is not None else 1.
    al=np.full((S,S),255,np.uint8)
    if planta=='arm': al=255-np.clip((np.minimum(arm[...,1],arm[...,2]).astype(np.float32)-225)*12,0,255).astype(np.uint8)
    elif planta=='negro':
        m=(c.max(2)>14).astype(np.uint8)*255; al=cv2.GaussianBlur(cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((3,3))),(0,0),.8); ix=distance_transform_edt(cv2.erode(m,np.ones((3,3)))==0,return_indices=True)[1]; c=c[ix[0],ix[1]]; nn=nn[ix[0],ix[1]]
    c=c*(.35+.65*ao)*np.array(tinte[::-1],np.float32); g=c@np.array([.11,.59,.3],np.float32); c=g[...,None]+(c-g[...,None])*sat; cv2.imwrite(f'{PUB}/texturas/{out}_c.jpg',np.clip(c,0,255).astype(np.uint8),[1,90])
    cv2.imwrite(f'{PUB}/texturas/{out}_n.jpg',np.dstack([nn[...,1],al,nn[...,2]]) if planta else np.dstack([ro,nn[...,1],nn[...,2]]),[1,92]); print(out,'media',(np.clip(c,0,255).reshape(-1,3).mean(0)[::-1]/255).round(3),'alfa',round(al.mean()/255,2),flush=True)
def hacer(k): return not solo or k in solo
if hacer('rocas'):
    tex('rock_moss_set_01','rm1',2048); tex('rock_moss_set_02','rm2',2048)
    for i,n in enumerate(['rock01','rock02','rock04','rock05','rock03','rock06']): q=centrar(unir(partes('rock_moss_set_01',lambda p:p['n'].endswith(n))),rad=1.,abajo=False); sale(f'rm1_{i}',q,4200); sale(f'rm1l_{i}',q,520)
    for i,n in enumerate(['07','08','09','10','11','12','13']): q=centrar(unir(partes('rock_moss_set_02',lambda p:p['n'].endswith(n))),rad=1.,abajo=False); sale(f'rm2_{i}',q,900); sale(f'rm2l_{i}',q,130)
    tex('boulder_01','penon',2048,tinte=(.86,.90,.95),sat=.42); sale('penon',centrar(unir(mod('boulder_01')),rad=1.),14000)
if hacer('maderas'):
    tex('dead_tree_trunk','leno1',1024); tex('dead_tree_trunk_02','leno2',2048); tex('tree_stump_01','tocon1',1024); tex('tree_stump_02','tocon2',1024); tex('dry_branches_medium_01','rama',1024); tex('bark_debris_01','astilla',1024); tex('pine_roots','raiz',1024,sub='_a')
    sale('leno1',centrar(unir(mod('dead_tree_trunk'))),2600); sale('leno2',centrar(unir(mod('dead_tree_trunk_02')),abajo=True),4200)
    for i in (1,2): q=centrar(unir(mod(f'tree_stump_0{i}')),base=0.); sale(f'tocon{i}',q,3600)
    for i,a in enumerate('abc'): sale(f'rama_{i}',centrar(unir(partes('dry_branches_medium_01',lambda p:p['n'].endswith('_'+a)))),620)
    for i,a in enumerate('ab'): sale(f'astilla_{i}',centrar(unir(partes('bark_debris_01',lambda p:p['n'].endswith('_'+a)))),260)
    sale('raiz',centrar(unir(partes('pine_roots',lambda p:p['n'].endswith('_a'))),base=.0),3400)
if hacer('plantas'):
    tex('fern_02','helecho',1024,'arm'); tex('grass_medium_01','pasto',2048,'negro'); tex('grass_medium_02','coiron',1024,'negro'); tex('celandine_01','flor',1024,'negro'); tex('shrub_03','yuyo',1024,'nada'); tex('shrub_02','mata',1024,'nada')
    for i,a in enumerate('adbc'): sale(f'helecho_{i}',centrar(unir(partes('fern_02',lambda p:p['n'].endswith('_'+a))),base=0.),9999); 
    sale('helechol',centrar(unir(partes('fern_02',lambda p:p['n'].endswith('_a'))),base=0.),330)
    def mata(noms,R,n,s=(1.2,1.9)):
        L=[]
        for i in range(n):
            q=centrar(unir(partes('grass_medium_01',lambda p:noms[i%len(noms)] in p['n'])),base=0.); a=rng.uniform(0,6.28); c,s_=math.cos(a),math.sin(a); M=np.array([[c,0,s_],[0,1,0],[-s_,0,c]]); e=rng.uniform(*s); r=R*rng.random()**.5; b=rng.uniform(0,6.28); L.append(dict(V=q['V']@M.T*e+[r*math.cos(b),0,r*math.sin(b)],N=q['N']@M.T,U=q['U'],I=q['I']))
        return unir(L)
    sale('pasto_0',mata(['tall_a','tall_b','tall_c','small_b'],.26,6),2300); sale('pasto_1',mata(['mid_b','tall_c','small_b','tall_a'],.24,5),2600); sale('pastol',mata(['tall_a','tall_b'],.26,2,(1.9,2.4)),420)
    for i,a in enumerate('ec'): sale(f'coiron_{i}',centrar(unir(partes('grass_medium_02',lambda p:p['n'].endswith('_'+a))),base=0.),1700)
    for i,a in enumerate('abe'): sale(f'flor_{i}',centrar(unir(partes('celandine_01',lambda p:'_01_'+a in p['n'])),base=0.),640)
    for i,a in enumerate('ab'): sale(f'yuyo_{i}',centrar(unir(partes('shrub_03',lambda p:p['n'].endswith('_'+a))),base=0.),1900)
    for i,a in enumerate('abcd'): q=centrar(unir(partes('shrub_02',lambda p:p['n'].endswith('_'+a))),base=0.); sale(f'mata_{i}',q,99999); sale(f'matal_{i}',ralea(q,.28),99999)
if hacer('arbustos'):
    tex('searsia_lucida','laura_t',1024); tex('searsia_lucida','laura_h',1024,'negro')
    for i,a in enumerate('abcde'):
        t=partes('searsia_lucida',lambda p:f'_lucida_{a}_' in p['n'] and p['m']=='searsia_lucida'); h=partes('searsia_lucida',lambda p:f'_lucida_{a}_' in p['n'] and p['m'].endswith('leaves')); al=unir(t+h); c=(al['V'].max(0)+al['V'].min(0))/2; T,H=unir(t),unir(h)
        for q in (T,H): q['V']=q['V']-[c[0],0,c[2]]
        sale(f'laura_t{i}',T,2600); sale(f'laura_h{i}',ralea(H,.55),9000); sale(f'laura_l{i}',ralea(H,.10,2.3),1500)
if hacer('nuevos'):
    # trebol (vinagrillo escaneado): cada mancha junta varias matitas; hojas de geometria, sin recorte, asi quedan nitidas
    tex('shrub_sorrel_01','trebol',1024,'nada')
    def mancha(n,R,noms,s,hunde=.0):
        L=[]
        for i in range(n):
            q=centrar(unir(partes('shrub_sorrel_01',lambda p:p['n'][-1]==noms[i%len(noms)])),base=None); a=rng.uniform(0,6.28); c,s_=math.cos(a),math.sin(a); M=np.array([[c,0,s_],[0,1,0],[-s_,0,c]]); e=rng.uniform(*s); r=R*((i+.5)/n)**.5; b=i*2.39996+rng.uniform(-.3,.3)
            V=q['V']@M.T*e; V[:,1]*=.80; V=V+[r*math.cos(b),-hunde*rng.random()-.004,r*math.sin(b)]; N=q['N']@M.T; N=N*[.6,1,.6]+[0,.5,0]; N/=np.linalg.norm(N,axis=1)[:,None]; t=cv2.imread(f'{SRC}/shrub_sorrel_01/2k/textures/shrub_sorrel_01_diff_2k.jpg') if i==0 else t; u=q['U'][q['I']].mean(1)%1; w=t[(u[:,1]*2047).astype(int),(u[:,0]*2047).astype(int)].astype(int); fl=(w[:,2]>w[:,1]*1.12)&(w[:,0]>w[:,1]*.95); L.append(dict(V=V,N=N,U=q['U'],I=q['I'] if rng.random()<.12 else q['I'][~fl]))
        return unir(L)
    sale('trebol_0',mancha(30,.36,'bdcafbdc',(1.25,1.9),.02),2700); sale('trebol_1',mancha(27,.36,'dbfcdakb',(1.2,1.8),.02),2500); sale('trebol_2',mancha(22,.36,'bcdfcb',(1.6,2.3),.02),800); sale('trebol_l',mancha(13,.37,'bcdf',(2.4,3.2),.03),260)
    # ortiga y romaza
    tex('nettle_plant','ortiga',1024,'negro'); tex('weed_plant_02','romaza',1024,'negro')
    N_=sorted({p['n'] for p in mod('nettle_plant')}); W_=sorted({p['n'] for p in mod('weed_plant_02')}); print(N_,W_)
    for i,a in enumerate(N_[:4]): q=centrar(unir(partes('nettle_plant',lambda p:p['n']==a)),base=0.); sale(f'ortiga_{i}',q,2600); sale(f'ortigal_{i}',q,520)
    for i,a in enumerate(W_[:4]): q=centrar(unir(partes('weed_plant_02',lambda p:p['n']==a)),base=0.); sale(f'romaza_{i}',q,1500); sale(f'romazal_{i}',q,300)
    # arbustos: hoja carnosa (chaura) y aguja fina (neneo)
    tex('othonna_cerarioides','chaura',1024,'negro'); tex('wild_rooibos_bush','neneo',1024,'negro'); O_=sorted({p['n'] for p in mod('othonna_cerarioides')}); K_=sorted({p['n'] for p in mod('wild_rooibos_bush')}); print(O_,K_)
    def tam(n,a): return sum(len(p['I']) for p in partes(n,lambda p:p['n']==a))
    for i,a in enumerate(sorted(O_,key=lambda a:-tam('othonna_cerarioides',a))[:3]):
        h=unir(partes('othonna_cerarioides',lambda p:p['n']==a and p['m'].endswith('leaves'))); t=unir(partes('othonna_cerarioides',lambda p:p['n']==a and not p['m'].endswith('leaves'))); f=min(1,7000/len(h['I'])); T=dict(t); sale(f'chaura_{i}',centrar(unir([t,ralea(h,f)]),base=0.),9000); sale(f'chaural_{i}',centrar(unir([ralea(h,900/len(h['I']),3.2)]),base=0.),900)
    for i,a in enumerate(sorted(K_,key=lambda a:-tam('wild_rooibos_bush',a))[:3]): q=centrar(unir(partes('wild_rooibos_bush',lambda p:p['n']==a)),base=0.); sale(f'neneo_{i}',q,9000); sale(f'neneol_{i}',ralea(q,.16,2.4),1500)
    # musgo: colchon de brotes
    tex('moss_01','musguito',1024,'negro'); B_=sorted({p['n'] for p in mod('moss_01')}); print(B_)
    L=[]
    for i in range(64):
        q=centrar(unir(partes('moss_01',lambda p:p['n']==B_[i%len(B_)])),base=0.); a=rng.uniform(0,6.28); c,s_=math.cos(a),math.sin(a); M=np.array([[c,0,s_],[0,1,0],[-s_,0,c]]); r=.17*((i+.5)/64)**.5; b=i*2.39996; h=np.ptp(q['V'][:,1]); e=rng.uniform(.030,.055)/max(h,1e-4); N=q['N']@M.T*[.5,1,.5]+[0,.7,0]; N/=np.linalg.norm(N,axis=1)[:,None]; L.append(dict(V=q['V']@M.T*e+[r*math.cos(b),-.006,r*math.sin(b)],N=N,U=q['U'],I=q['I']))
    sale('musguito',unir(L),1500)
if hacer('muelle'):
    # tablones y postes de un muelle viejo escaneado, sueltos: el juego arma la pasarela pieza por pieza
    for sub,nom in (('_planks','muelle'),('_poles','postes')):
        tex('modular_wooden_pier',nom,2048,sub=sub); q=unir(partes('modular_wooden_pier',lambda p:p['m'].endswith(sub))); k,lt,lv=comps(q); P=[]
        for c in range(k):
            I=q['I'][lt==c]
            if len(I)<40: continue
            z=compacta(q,I); V=z['V']; m=V.mean(0); w,ev=np.linalg.eigh(np.cov((V-m).T)); X=ev[:,2]; Z=ev[:,1]; Y=np.cross(Z,X); R=np.stack([X,Y,Z],1)
            if np.linalg.det(R)<0: R[:,2]*=-1
            if sub=='_planks' and R[1,1]<0: R[:,1]*=-1; R[:,2]*=-1
            V=(V-m)@R; d=np.ptp(V,axis=0); V-=(V.max(0)+V.min(0))/2; P.append((d,dict(V=V,N=z['N']@R,U=z['U'],I=z['I'])))
        P=[p for p in P if p[0][0]>(1.2 if sub=='_planks' else .9)]; P.sort(key=lambda p:-p[0][0]); print(nom,k,len(P),[(p[0].round(2).tolist(),len(p[1]['I'])) for p in P][:60])
        T=unir([p[1] for p in P]); pz=[]; a=b=0
        for d,z in P: pz.append([a,len(z['V']),b*3,len(z['I'])*3,*[round(float(t),3) for t in d]]); a+=len(z['V']); b+=len(z['I'])
        n=len(T['V']); c=json.dumps({'n':n,'t':len(T['I']),'huesos':[],'uv':1,'piezas':pz}).encode(); c+=b' '*((4-len(c)%4)%4); dt=np.zeros((n,4),np.uint8); dt[:,1]=255; U=T['U'].copy(); U[:,1]=1-U[:,1]
        open(f'{PUB}/mallas/{nom}.bin','wb').write(np.uint32(len(c)).tobytes()+c+T['V'].astype(np.float32).tobytes()+np.c_[(T['N']*127).round().astype(np.int8),np.zeros(n,np.int8)].tobytes()+dt.tobytes()+U.astype(np.float32).tobytes()+T['I'].astype(np.uint32).tobytes())
if hacer('fuego'): tex('stone_fire_pit','fogon',1024); sale('fogon',unir(mod('stone_fire_pit')),3600)
if hacer('objetos'):
    tex('wooden_picnic_table','mesa_a',1024,sub='_top'); tex('wooden_picnic_table','mesa_b',1024,sub='_bottom'); sale('mesa_a',unir(partes('wooden_picnic_table',lambda p:p['m'].endswith('_table'))),99999); sale('mesa_b',unir(partes('wooden_picnic_table',lambda p:p['m'].endswith('_bottom'))),99999)
    tex('painted_wooden_chair_02','silla',1024); sale('silla',unir(mod('painted_wooden_chair_02')),99999); tex('small_plastic_torch','linterna',1024); sale('linterna',unir(partes('small_plastic_torch',lambda p:not p['m'].endswith('glass'))),99999)
if hacer('acantilados'):
    for i,n in enumerate([None,None,'rock_face_01','namaqualand_cliff_02']):
        if not n: continue
        q=unir(mod(n)); print(n,np.ptp(q['V'],axis=0).round(1),len(q['I']),q['N'].mean(0).round(2)); tex(n,f'risco{i}',2048,tinte=(.70,.73,.74),sat=.22); q=centrar(q,rad=1.); sale(f'risco_{i}',q,9000); sale(f'riscol_{i}',q,1500)
fin()
