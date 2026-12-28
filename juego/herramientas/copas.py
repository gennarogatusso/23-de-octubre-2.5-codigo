"""Ramas de coniferas escaneadas (Poly Haven, CC0) fotografiadas a un atlas: vista de arriba y de costado, con color, recorte y normales.
Uso: python3 copas.py <carpeta con modelo/2k> <gl.py dir> <follaje original> <salida _c.jpg/_n.jpg sin extension>"""
import sys,numpy as np,cv2; from numba import njit,prange; from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; from scipy.spatial import cKDTree
SRC,GL,FOL,OUT=sys.argv[1:5]; sys.path.insert(0,GL); import gl
@njit(cache=True)
def pinta(P,N,U,I,T,Z,C,NO,S):
    H,W=T.shape[:2]
    for t in range(len(I)):
        a,b,c=I[t]; x0,y0=P[a,0],P[a,1]; x1,y1=P[b,0],P[b,1]; x2,y2=P[c,0],P[c,1]; d=(x1-x0)*(y2-y0)-(x2-x0)*(y1-y0)
        if abs(d)<1e-9: continue
        for y in range(max(0,int(min(y0,y1,y2))),min(S-1,int(max(y0,y1,y2))+1)+1):
            for x in range(max(0,int(min(x0,x1,x2))),min(S-1,int(max(x0,x1,x2))+1)+1):
                px,py=x+.5,y+.5; w1=((px-x0)*(y2-y0)-(x2-x0)*(py-y0))/d; w2=((x1-x0)*(py-y0)-(px-x0)*(y1-y0))/d; w0=1-w1-w2
                if w0<-.02 or w1<-.02 or w2<-.02: continue
                z=w0*P[a,2]+w1*P[b,2]+w2*P[c,2]
                if z>Z[y,x]:
                    Z[y,x]=z; u=(w0*U[a,0]+w1*U[b,0]+w2*U[c,0])%1.; v=(w0*U[a,1]+w1*U[b,1]+w2*U[c,1])%1.; q=T[min(H-1,int(v*H)),min(W-1,int(u*W))]
                    for k in range(3): C[y,x,k]=q[k]; NO[y,x,k]=w0*N[a,k]+w1*N[b,k]+w2*N[c,k]
def arbol(n,letra):
    M=gl.cargar(f'{SRC}/{n}/2k/{n}_2k.gltf'); L=[q for q in M if f'_{letra}_' in q['n']]; tw=[q for q in L if 'twig' in q['m']][0]; br=[q for q in L if q['m'].endswith('bark') or q['m'].endswith('branches')][0]; tt=cv2.imread(f'{SRC}/{n}/2k/textures/{tw["m"]}_diff_2k.jpg'); tb=cv2.imread(f'{SRC}/{n}/2k/textures/{br["m"]}_diff_2k.jpg'); return tw,br,tt,tb
def comp(q):
    _,inv=np.unique(q['V'].round(4),axis=0,return_inverse=True); inv=inv.ravel(); I=inv[q['I']]; n=inv.max()+1; k,l=connected_components(coo_matrix((np.ones(len(I)*2,np.int8),(np.r_[I[:,0],I[:,1]],np.r_[I[:,1],I[:,2]])),(n,n)),False); return k,l[I[:,0]],l[inv]
def ramas(n,letra):
    tw,br,tt,tb=arbol(n,letra); k,lt,lv=comp(br); V=br['V']; cx=np.median(V[:,0]); cz=np.median(V[:,2]); R=[]
    for c in range(k):
        i=np.where(lv==c)[0]
        if len(i)<8: continue
        v=V[i]; r=np.hypot(v[:,0]-cx,v[:,2]-cz); a,b=v[r.argmin()],v[r.argmax()]; L=np.linalg.norm(b-a)
        if L>.7: R.append((c,a,b,L,i))
    pts=np.vstack([V[r[4]] for r in R]); own=np.concatenate([np.full(len(r[4]),j) for j,r in enumerate(R)]); kd=cKDTree(pts)
    def reparte(q,lt,k,tope): # cada ramita entera va a la rama grande mas cercana a su base
        cen=q['V'][q['I']].mean(1); d,i=kd.query(cen,workers=-1); o=np.lexsort((d,lt)); lu,pr=np.unique(lt[o],return_index=True); r=np.full(k,-1); r[lu]=np.where(d[o][pr]<tope,own[i[o][pr]],-1); return r[lt]
    kt,ltt,_=comp(tw); de=reparte(tw,ltt,kt,.35); db=reparte(br,lt,k,.25)
    for j,r in enumerate(R): db[lt==r[0]]=j
    cnt=np.bincount(de[de>=0],minlength=len(R)); print(n,letra,'ramas',len(R),'largo',np.round(sorted([r[3] for r in R])[-6:],2),'tri/rama',np.sort(cnt)[-5:]); return dict(tw=tw,br=br,tt=tt,tb=tb,R=R,de=de,db=db,cnt=cnt)
def foto(grupo,S=1024,ss=3):
    """grupo: (arbol, rama, de costado, angulo, escala, corrimiento a lo largo, delante)"""
    G=[]
    for A,j,lado,an,es,co,dl in grupo:
        c,a,b,L,_=A['R'][j]; D=(b-a)/L; up=np.array([0,1,0.]); X=np.cross(D,up); X/=np.linalg.norm(X); Y=np.cross(X,D); Y*=np.sign(Y[1]) or 1
        B=np.stack([Y,D,X],1) if lado else np.stack([X,D,Y],1); ca,sa=np.cos(an),np.sin(an); B=B@np.array([[ca,-sa,0],[sa,ca,0],[0,0,1.]])
        for q,tx,I in ((A['tw'],A['tt'],A['tw']['I'][A['de']==j]),(A['br'],A['tb'],A['br']['I'][A['db']==j])): u,r=np.unique(I,return_inverse=True); G.append(((q['V'][u]-a)@B*es/L+np.array([0,co,dl]),q['N'][u]@B,q['U'][u].astype(np.float64),r.reshape(-1,3),tx))
    al=np.vstack([g[0] for g in G]); y1=np.percentile(al[:,1],99.95); x0,x1=np.percentile(al[:,0],[.05,99.95]); hx=max(-x0,x1); K=S*ss; e=K*.985/max(y1,2*hx); Z=np.full((K,K),-1e9); C=np.zeros((K,K,3),np.uint8); NO=np.zeros((K,K,3),np.float32)
    for P,N,U,I,tx in G: pinta(np.c_[K/2+P[:,0]*e,K-2-P[:,1]*e,P[:,2]],N.astype(np.float64),U,I,tx,Z,C,NO,K)
    m=Z>-1e8; z=np.where(m,Z,0); lo,hi=np.percentile(Z[m],3),np.percentile(Z[m],97); oc=np.clip((z-lo)/(hi-lo),0,1); zb=cv2.blur(np.where(m,Z,lo).astype(np.float32),(ss*14,ss*14)); so=np.clip(1+(z-zb)*12,.5,1.1)*(.62+.38*oc); col=C*so[...,None]; NO*=np.where(NO[...,2:3]<0,-1,1); NO/=np.maximum(np.linalg.norm(NO,axis=2,keepdims=True),1e-6)
    mm=cv2.resize(m.astype(np.float32),(S,S),interpolation=cv2.INTER_AREA); f=lambda q: cv2.resize((q*m[...,None]).astype(np.float32),(S,S),interpolation=cv2.INTER_AREA)/np.maximum(mm,1e-3)[...,None]
    return np.clip(f(col),0,255),f(NO),mm
def relleno(c,n,a): # color hasta el borde para que los mipmaps no hagan halo
    from scipy.ndimage import distance_transform_edt; ix=distance_transform_edt(a<.35,return_indices=True)[1]; return c[ix[0],ix[1]],n[ix[0],ix[1]]
if __name__=='__main__':
    F=cv2.imread(FOL+'_c.jpg'); FN=cv2.imread(FOL+'_n.jpg'); AC,AN=F.copy(),FN.copy(); S=1024
    A=ramas('fir_tree_01','a'); E=ramas('fir_sapling_medium','a'); info=[]
    def elige(A,lo,hi,k,salto=1): # ramas pobladas, de largo parecido
        c=[(A['cnt'][j]/r[3],j) for j,r in enumerate(A['R']) if lo<r[3]<hi]; c.sort(reverse=True); return [j for _,j in c[::salto][:k]]
    jo=elige(A,1.5,3.2,9,2); js=elige(E,.9,2.2,5,1); T=lambda i:(A,jo[i]); Q=lambda i:(E,js[i%len(js)])
    ab=lambda a,b,c,d,e,l=0: [(*a,l,0,1,0,0),(*b,l,.62,.80,.10,-.05),(*c,l,-.62,.80,.14,-.06),(*d,l,.36,.72,.34,.04),(*e,l,-.36,.72,.38,.05)]
    celdas=[((0,0),ab(T(0),T(1),T(2),T(3),T(4)),0),((1,0),ab(T(5),T(2),T(6),T(7),T(0)),0),((2,0),ab(Q(0),Q(1),Q(2),T(3),T(5)),0),((0,2),ab(T(1),T(3),T(0),T(6),T(2),1),0),((2,2),ab(T(4),T(5),T(7),T(8),T(1),1),0),((3,2),ab(T(6),Q(1),Q(0),T(2),T(8),1),0),((1,3),ab(T(8),T(4),T(3),T(0),T(7)),0),((2,3),ab(T(3),T(6),T(1),T(5),T(8)),1)]
    for (cx,cy),g,seco in celdas:
        c,n,a=foto(g); c=(lambda l: l[...,None]*np.array([.42,.72,1.12]))(c.mean(2)*1.05) if seco else c; al=cv2.GaussianBlur(np.clip((a-.05)*1.5,0,1),(0,0),.6); c,n=relleno(c,n,a); y,x=cy*S,cx*S; AC[y:y+S,x:x+S]=c; AN[y:y+S,x:x+S]=np.dstack([n[...,1]*.5+.5,al,n[...,0]*.5+.5]).clip(0,1)*255; print(cx,cy,'cubre',round(float(a.mean()),3),flush=True)
    cv2.imwrite(OUT+'_c.jpg',AC,[1,91]); cv2.imwrite(OUT+'_n.jpg',AN,[1,92])
    o=(AC*(AN[...,1:2]/255.)+120*(1-AN[...,1:2]/255.)).astype(np.uint8); cv2.imwrite('/tmp/v.jpg',cv2.resize(o,(1400,1400),interpolation=3))
