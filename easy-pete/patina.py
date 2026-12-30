"""Deterministic tileable shop paint, desert dust and fabric, shared by Blender and NIF."""
import numpy as np

def swatch(rgb,metal,rough,grain,emit):
    n={'steel':384,'denim':256,'canvas':256,'felt':256,'leather':256}.get(grain,64)
    rng=np.random.default_rng(int(rgb,16))
    v,u=np.mgrid[:n,:n]/n
    def layer(k):
        a=rng.normal(0,1,(k,k))
        i,j=np.floor(u*k).astype(int),np.floor(v*k).astype(int)
        x,y=u*k-i,v*k-j
        x*=x*(3-2*x)
        y*=y*(3-2*y)
        return (a[i,j]*(1-x)+a[(i+1)%k,j]*x)*(1-y)+(a[i,(j+1)%k]*(1-x)+a[(i+1)%k,(j+1)%k]*x)*y
    def mix(a,b,f):
        t=np.clip(f,0,1)[:,:,None]
        return a*(1-t)+np.array(b)*t
    dust=layer(4)*.52+layer(8)*.33+layer(19)*.27+layer(43)*.16
    noise=rng.normal(0,1,(n,n))
    weave=np.sin(2*np.pi*u*41)*np.sin(2*np.pi*v*41)
    twill=np.sin(2*np.pi*(u+v)*46)
    base=np.array(list(bytes.fromhex(rgb)))[None,None,:]
    grain_height={'steel':.026*noise+.016*layer(51),
                  'denim':.104*twill+.042*noise+.097*weave,
                  'felt':.079*noise+.027*layer(47),'leather':.039*noise+.036*layer(32),
                  'canvas':.114*weave+.054*noise+.031*layer(30),'matte':0*noise}[grain]
    height=grain_height.copy()
    paint=base*(1+grain_height[:,:,None])
    if grain!='matte':
        paint*=1+.094*dust[:,:,None]
        paint=mix(paint,[183,150,109],.27*(dust+.085*noise-.37))
        paint=mix(paint,[59,45,28],.22*(-dust+.048*noise-.32))
    if grain=='steel':
        # Chips cluster together in islands with a thin black oxide border.
        cut=layer(28)*.44+layer(57)*.31+layer(122)*.21+.26*dust+.081*noise
        paint=mix(paint,[60,50,38],(cut-.795)*5.4)
        paint=mix(paint,[143,81,44],(cut-.946)*6.3)
        paint=mix(paint,[175,166,138],(cut-1.079)*4.16)
        height-=np.clip(cut-.74,0,.34)*1.5
        # Short, hairline scratches that darken on one side and catch on the other.
        for _ in range(43):
            a,b=rng.uniform(.06,.94,2)
            theta=rng.uniform(0,6.28)
            c,s=np.cos(theta),np.sin(theta)
            ln=rng.uniform(.013,.069)
            along=((u-a)*c+(v-b)*s)/ln
            across=((u-a)*s-(v-b)*c+along**2*.0012)*n
            mask=np.clip(1-abs(along),0,1)*np.clip(1.32-abs(across),0,1)
            paint=mix(paint,[46,38,26],mask*.88)
            paint=mix(paint,[209,196,166],np.roll(mask,1,0)*.72)
            height-=mask*.23
    normal=np.zeros((n,n,4))
    normal[:,:,0]=128+73*(np.roll(height,-1,axis=1)-height)
    normal[:,:,1]=128+73*(np.roll(height,1,axis=0)-height)
    normal[:,:,2]=253
    normal[:,:,3]=round((1-rough)*(12+metal*30))
    diffuse=np.concatenate((paint,np.full((n,n,1),255)),axis=2)
    return [np.uint8(np.clip(m,0,255)) for m in (diffuse,normal)]
