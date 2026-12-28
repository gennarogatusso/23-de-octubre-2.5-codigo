import numpy as np,soundfile as sf
SR=44100; rng=np.random.default_rng(5); O=__import__('sys').argv[1].rstrip('/')+'/'
def tr(f,dec,n,a): t=np.arange(n)/SR; return a*np.sin(2*np.pi*f*t+rng.uniform(0,6))*np.exp(-t/dec)
def clic(f0,g):
    n=int(.13*SR); x=np.zeros(n)
    for t0,k in ((.004,.55),(.034,1.)):
        i=int(t0*SR); m=n-i; b=rng.standard_normal(m)*np.exp(-np.arange(m)/SR/.0011)*.8; x[i:]+=k*(b+tr(f0,.0030,m,.7)+tr(f0*1.83,.0021,m,.5)+tr(f0*2.9,.0013,m,.4)+tr(310,.007,m,.45))
    return x/np.abs(x).max()*g
sf.write(O+'linterna_1.ogg',clic(2650,.7),SR); sf.write(O+'linterna_2.ogg',clic(2380,.7),SR)
n=int(.75*SR); x=np.zeros(n)
for t0 in (.02,.09,.13,.24,.31,.36,.47): 
    i=int((t0+rng.uniform(0,.02))*SR); m=min(n-i,int(.09*SR)); f=rng.uniform(1500,2900); x[i:i+m]+=rng.uniform(.4,1)*(tr(f,.012,m,.6)+tr(f*2.31,.008,m,.4)+tr(f*3.4,.004,m,.3)+rng.standard_normal(m)*np.exp(-np.arange(m)/SR/.0015)*.4)
sf.write(O+'pilas.ogg',x/np.abs(x).max()*.6,SR)
