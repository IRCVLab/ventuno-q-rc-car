"""Optical heading and focus of expansion on CAMERA0, with nominal equidistant optics."""
import cv2,numpy as np, math,sys,json,struct
cv2.setNumThreads(1)
F=math.hypot(320,180)/1.2808493
C=np.array([319.5,179.5])
def rays(x):
    z=x-C
    a=np.linalg.norm(z,axis=1,keepdims=True)/F
    return np.hstack((z*np.sinc(a/np.pi)/F,np.cos(a)))
def features(pic):
    mask=np.ones(pic.shape,np.uint8)
    mask[:12]=mask[-12:]=mask[:,:12]=mask[:,-12:]=0
    pts=cv2.goodFeaturesToTrack(pic,700,.005,8,mask=mask,blockSize=5)
    if pts is None or len(pts)<60 or pic.mean()<35 or pic.mean()>230:raise ValueError('texture')
    return pts.astype('f')
def match(pics):
    p=features(pics[0])
    u=p.copy()
    for a,b in zip(pics,pics[1:]):
        cfg=dict(winSize=(21,21),maxLevel=3)
        v,k,e=cv2.calcOpticalFlowPyrLK(a,b,u,None,**cfg)
        back,k2,_=cv2.calcOpticalFlowPyrLK(b,a,v,None,**cfg)
        m=(k.ravel()>0)&(k2.ravel()>0)&(e.ravel()<24)&(np.linalg.norm(back-u,axis=2).ravel()<.9)
        p,u=p[m],v[m]
        if len(p)<50:raise ValueError('texture')
    # Refit from the original patch to avoid accumulating tracking error.
    v,k,e=cv2.calcOpticalFlowPyrLK(pics[0],pics[-1],p,u.copy(),winSize=(19,19),maxLevel=1,flags=cv2.OPTFLOW_USE_INITIAL_FLOW)
    m=(k[:,0]>0)&(e[:,0]<18)&(np.linalg.norm(v-u,axis=2)[:,0]<2)
    p=p[m,0];q=v[m,0]
    if len(p)<48 or np.ptp(p[:,0])<280 or np.ptp(p[:,1])<115:raise ValueError('texture')
    return p,q

def solve(p,q):
    # Static scene: b ~ R a - depth * translation. Fit the epipolar planes,
    # accounting for camera offset ahead of the axle and pitch/roll vibration.
    a,b=rays(p),rays(q)
    def residual(x):
        rot=cv2.Rodrigues(x[:3])[0]
        normals=np.cross(b,np.array([x[3],x[4],1.]))
        return F*np.sum((a@rot.T)*normals,1)/np.maximum(.1,np.linalg.norm(normals,axis=1))
    def fit(x):
        for i in range(20):
            r=residual(x)
            J=np.stack([(residual(x+dx)-r)/1e-5 for dx in np.eye(5)*1e-5],1)
            w=1/(1+(r/max(.46,3*.73**i))**2)
            penalty=np.array([300,1,200,2,2])
            h=J.T@(J*w[:,None])+np.diag(penalty)
            d=np.linalg.solve(h,J.T@(r*w)+penalty*x)
            x-=np.clip(d,[-.06,-.12,-.03,-.3,-.17],[.06,.12,.03,.3,.17])
            if np.linalg.norm(d)<.000005:break
        return x,h
    dx=-np.median(q[:,0]-p[:,0])/F
    options=[]
    for factor in (.7,1.,.25):
        x,h=fit(np.array([0.,-dx*factor,0.,np.clip(dx*3,-.6,.6),0.]))
        rot=cv2.Rodrigues(x[:3])[0]
        aa=a@rot.T
        n=np.cross(b,[*x[3:],1])
        k=(np.sum(np.cross(b,aa)*n,1)/np.maximum(.01,np.sum(n*n,1)))*F
        r=abs(residual(x))
        keep=(r<1.35)&(k>-.7)
        score=np.sum(np.minimum(r,2)+np.clip(-k,0,2))
        options.append((score,x,keep,k,r,h))
    _,x,keep,k,r,h=min(options,key=lambda f:f[0])
    if keep.sum()<40 or keep.mean()<.52 or np.percentile(k[keep],75)<1.05:raise ValueError('parallax')
    if np.count_nonzero(keep&(p[:,0]<300))<10 or np.count_nonzero(keep&(p[:,0]>340))<10:raise ValueError('texture')
    if np.linalg.norm(x[:3])>.25 or abs(x[0])>.045 or abs(x[2])>.045:raise ValueError('bump')
    err=np.sqrt(np.diag(np.linalg.inv(h)))*max(.24,np.median(r[keep])*1.5)
    if err[1]>.012:raise ValueError('uncertain')
    return dict(yaw=round(float(-np.degrees(x[1])),4),foe=np.round(x[3:]*F,2).tolist(),
        tilt=np.round(np.degrees(x[[0,2]]),3).tolist(),n=int(keep.sum()),inliers=round(float(keep.mean()),2),
        error=round(float(np.degrees(err[1])),3),foe_error=np.round(err[3:]*F,2).tolist(),
        residual=round(float(np.median(r[keep])),3),parallax=round(float(np.percentile(k[keep],75)),2))
def estimate(pics):
    return solve(*match(pics))
def decode(j):
    a=cv2.imdecode(np.frombuffer(j,np.uint8),cv2.IMREAD_GRAYSCALE)
    if a is None or a.shape!=(360,640):raise ValueError('camera')
    return a
def rectify_map(offset):
    # Rotate the nominal fisheye ray field into measured travel direction.
    # Offset is from the fitted pinhole-normalized epipole, in units of F.
    if offset is None:return None
    dx,dy=offset
    if not (abs(dx)<=65 and abs(dy)<=68):raise ValueError('alignment range')
    a=np.array([dx/F,dy/F,1.])
    a/=np.linalg.norm(a)
    axis=np.cross([0,0,1.],a)
    norm=np.linalg.norm(axis)
    if norm<1.e-6:return None
    rot=cv2.Rodrigues(axis*(np.arcsin(norm)/norm))[0]
    y,x=np.mgrid[:360,:640]
    v=rays(np.stack([x.ravel(),y.ravel()],axis=1))@rot.T
    r=np.linalg.norm(v[:,:2],axis=1,keepdims=True)
    pixels=C+v[:,:2]*(F*np.arctan2(r,v[:,2:])/np.maximum(1e-9,r))
    return cv2.convertMaps(pixels.reshape(360,640,2).astype(np.float32),None,cv2.CV_16SC2)

if __name__=='__main__':
    src=sys.stdin.buffer
    while True:
        n=src.read(1)
        if not n:break
        try:
            images=[decode(src.read(struct.unpack('!I',src.read(4))[0])) for i in range(n[0])]
            result=estimate(images) if len(images)>1 else dict(n=len(features(images[0])))
        except Exception as ex:result=dict(error_code=str(ex)[:35])
        print(json.dumps(result),flush=True)
