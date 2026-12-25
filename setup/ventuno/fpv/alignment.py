"""Local fore/aft alignment. All motion requires a live operator and STM32 travel limit."""
from pathlib import Path
from collections import deque
import select,statistics,math,threading,os,subprocess,json,time,logging,struct,http.client

try:
    from drive_trace import emit
except ImportError:
    def emit(*args):pass

now=time.monotonic
class Reject(Exception):pass

class Measure:
    def __init__(self,bridge,permit,report):
        self.bridge=bridge
        self.permit=permit
        self.report=report
        self.frames=deque(maxlen=60)
        self.offset=0
    def feed(self,jpeg):
        if jpeg:self.frames.append((now(),jpeg))
    def check(self):
        if not self.permit():raise Reject("cancel")
        if not self.frames or now()-self.frames[-1][0]>.21:raise Reject("camera")
    def wait(self,seconds):
        end=now()+seconds
        while now()<end:
            self.check()
            time.sleep(.015)
    def stroke(self,power,ticks):
        self.check()
        b=self.bridge
        before=b.align()
        if before[0]==1 or any(before[4:]):raise Reject("busy")
        t=now()
        try:
            self.check()
            if not b.measure(power,ticks):raise Reject("busy")
            while True:
                time.sleep(.026)
                self.check()
                v=b.align(1)
                if v[0]!=1:break
                if now()-t>1:raise Reject("timeout")
        finally:
            stopped=b.align(-1)
            if any(stopped[4:]):raise Reject("stop")
        self.wait(.36)
        end=b.align()
        counts=[before[i]-end[i] for i in (1,2)]
        self.offset+=sum(counts)/2
        logging.info("align stroke power=%d ticks=%d status=%d actual=%s offset=%.1f",power,ticks,v[0],counts,self.offset)
        if v[0]!=2 or any(end[4:]) or end[3]!=before[3]:raise Reject("encoder")
        moved=[x if power>0 else -x for x in counts]
        if (min(moved)<max(8,.52*ticks) or max(moved)>ticks+85 or
            abs(moved[0]-moved[1])>min(48,max(14,.42*ticks))):raise Reject("traction")
        if abs(self.offset)>360:raise Reject("space")
        return counts,t
    def pair(self,count=104):
        if abs(self.offset)>75:raise Reject("space")
        self.report("forward")
        self.wait(.24)
        start=now()-.19
        forward,t1=self.stroke(14,count)
        self.report("return")
        front=now()
        if min(forward)<45:raise Reject("traction")
        rev=round(max(forward)-10+max(-24,min(24,self.offset-sum(forward)/2)))
        rev=max(30,min(count+20,rev))
        backward,t2=self.stroke(-14,rev)
        frames=[(round((t-start)*1000),f) for t,f in list(self.frames) if t>=start]
        self.report("estimate")
        if len(frames)<10 or abs(self.offset)>75:raise Reject("space")
        return dict(frames=frames,forward=forward,backward=backward,
                    peak=round((front-start)*1000),center=self.bridge.align()[3])

BASE=Path.home()/'.local/share/ventuno-fpv'
VISION=Path.home()/'.local/share/ventuno-seg-v6/qnn/bin/python'
CAMERA=BASE/'front-alignment.json'
PREVIOUS=BASE/'before-alignment.json'
MAX_RUNS=9

def cv_python():
    if VISION.exists():return str(VISION)
    return '/usr/bin/python3'

class Vision:
    def __init__(self):
        self.proc=subprocess.Popen([cv_python(),'-Bu',str(Path(__file__).with_name('align_vision.py'))],
            env=dict(os.environ,OPENBLAS_NUM_THREADS='1'),stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    def process(self,pics):
        p=self.proc
        p.stdin.write(bytes([len(pics)]))
        for data in pics:p.stdin.write(struct.pack('!I',len(data))+data)
        p.stdin.flush()
        if not select.select([p.stdout],[],[],3)[0]:raise Reject('vision')
        v=json.loads(p.stdout.readline())
        if 'error_code' in v:raise Reject(v['error_code'])
        return v
    def close(self):
        self.proc.terminate()
        try:self.proc.wait(1)
        except subprocess.TimeoutExpired:self.proc.kill();self.proc.wait()

def evaluate(v,obs):
    frames=obs['frames']
    peak=obs['peak']
    first=[j for t,j in frames if t<peak]
    last=[j for t,j in frames if t>=peak-90][::-1]
    if min(len(first),len(last))<5:raise Reject("camera")
    f,r=v.process(first),v.process(last)
    lf,rf=obs['forward']
    lb,rb=[-i for i in obs['backward']]
    u=f['yaw']*200/(lf+rf)
    w=r['yaw']*200/(lb+rb)
    if max(f['error'],r['error'])>.28 or abs(u-w)>max(.85,.45*max(abs(u),abs(w))):
        raise Reject('disagree')
    drift=(u+w)/2
    delta=((lf-rf)/(lf+rf)+(lb-rb)/(lb+rb))
    if abs(delta)>.08 and abs(drift)>.6 and drift*delta<0:raise Reject("traction")
    if abs(drift)>12:raise Reject('mechanical')
    return dict(center=obs['center'],yaw=round(drift,3),diff=round(delta,3),
                matches=min(f['n'],r['n']),front=f,back=r)

def recommendation(points):
    last=points[-1]
    y,p=last['yaw'],last['center']
    if abs(y)<=.32 and abs(last['diff'])<=.10:
        if len(points)>1 and points[-2]['center']==p and abs(points[-2]['yaw'])<=.32 and abs(points[-2]['diff'])<=.10:
            return None
        return p
    if abs(y)<=.32:raise Reject('traction')
    # Positive yaw means right drift. This linkage steers left as pulse width increases.
    slopes=[(y-x['yaw'])/(p-x['center']) for x in points[:-1] if abs(p-x['center'])>=18]
    if slopes:
        slope=statistics.median(slopes)
        # Stop probing if a large center change barely affected the turning rate.
        span=max(abs(p-x['center']) for x in points[:-1])
        if slope>=-.0015 or (span>=55 and slope>-.005):raise Reject('mechanical')
        gain=min(100.,max(6.,-.93/slope))
    else:gain=25.
    delta=round(max(-75,min(75,gain*y)))
    new=min(1873,max(1152,p+delta))
    for x in points[:-1]:
        if x['yaw']*y<0 and min(x['center'],p)<new<max(x['center'],p):break
        if x['yaw']*y<0 and abs(x['center']-p)>3:
            new=round((x['center']*abs(y)+p*abs(x['yaw']))/(abs(y)+abs(x['yaw'])))
    if new==p:raise Reject('limit')
    return new

def axis(points):
    # Fit the expansion point at zero curvature, not at a steering-biased camera pose.
    # Rigid camera lever arm causes a lateral displacement on bends.
    offsets=[]
    for point in points:
        for name in ('front','back'):
            item=point[name]
            if max(item['foe_error'])<19:
                offsets.append((item['yaw']*100/point['travel_'+name],item['foe']))
    if len(offsets)<4:raise Reject('uncertain')
    result=[]
    for i in (0,1):
        slopes=[(b[i]-a[i])/(v-u) for j,(u,a) in enumerate(offsets) for v,b in offsets[:j] if abs(v-u)>.8]
        slope=statistics.median(slopes) if slopes else (42. if i==0 else 0.)
        if i==0 and not -5<slope<110:raise Reject('uncertain')
        near=[a[i]-slope*u for u,a in offsets if abs(u)<.65]
        if len(near)<3 or max(near)-min(near)>24:raise Reject('uncertain')
        result.append(round(statistics.median(near),2))
    if abs(result[0])>65 or abs(result[1])>68:raise Reject('camera_mount')
    return result

def persist(pulse):
    # Use the existing keyboard service so its saved file and in-memory trim agree.
    def request(method,path,token=None):
        c=http.client.HTTPConnection("127.0.0.1",8765,timeout=.8)
        try:
            body=None if method=='GET' else json.dumps(dict(action='save',pulse=pulse))
            headers={} if not token else {"Content-Type":"application/json","Authorization":"Bearer "+token}
            c.request(method,path,body,headers)
            r=c.getresponse()
            if r.status!=200:raise Reject('save')
            return json.loads(r.read(2048))
        finally:c.close()
    token=request('GET','/session')['token']
    if request('POST','/steering',token)['pulses'][1]!=pulse:raise Reject('save')

def atomic(path,obj):
    BASE.mkdir(parents=True,exist_ok=True,mode=0o700)
    staging=path.with_suffix('.next')
    staging.write_text(json.dumps(obj))
    staging.replace(path)
def read_axis():
    if not CAMERA.is_file():return None
    return json.loads(CAMERA.read_text()).get('offset')

class Alignment:
    def __init__(self,bridge):
        self.b=bridge
        self.cancel=threading.Event()
        self.deadline=0.
        self.worker=None
        self.m=Measure(bridge,self.allowed,self.phase)
        self.state=dict(stage='wait',busy=False,center=0,saved=0,n=0,yaw=None,k=0,axis=read_axis())
    def allowed(self):
        return not self.cancel.is_set() and now()<self.deadline
    def phase(self,stage,**attrs):
        self.state=dict(self.state,stage=stage,**attrs)
    def handle(self,op,arg):
        if self.worker and self.worker.is_alive():
            if op==2 or now()>=self.deadline:self.cancel.set()
            elif op==0:self.deadline=now()+.245
        elif op in (0,4) and (op or self.state['stage']=='wait'):
            self.cancel.clear()
            self.deadline=now()+.245
            self.phase('setup',busy=True)
            self.worker=threading.Thread(target=self.execute,args=(op,arg),daemon=True)
            self.worker.start()
        return json.dumps(self.state,separators=(',',':')).encode('ascii')
    def ready(self):
        for i in range(20):
            if not self.allowed():raise Reject('cancel')
            z=self.b.align()
            if not any(z[4:]) and z[0]!=1:
                if self.state['saved']:return z[3]
                # The previous FPV neutral command has a 300 ms ownership timeout.
                time.sleep(.36)
                return self.b.align()[3]
            time.sleep(.05)
        raise Reject('busy')
    def verify_signal(self,pulse):
        # Observe three actual D9 cycles when parked. This does not measure shaft angle.
        self.phase(self.state['stage'],d9=0)
        for _ in range(2):
            r=self.b.servo_signal()
            width=int(statistics.median(r[2::2]))
            period=int(statistics.median(r[3::2]))
            emit('align_signal',pulse,r[0],r[1],width,period)
            if r[0]==r[1]==pulse and abs(width-pulse)<=35 and abs(period-20000)<=250:
                self.phase(self.state['stage'],d9=width)
                return
            time.sleep(.03)
        raise Reject('signal')
    def ramp(self,target,rollback=False):
        # Center changes bypass the MCU's ordinary steering rate limiter.
        # Only move the setpoint in small increments while both motors are off.
        if not 1152<=target<=1873:raise Reject('limit')
        z=self.b.align()
        if z[0]==1 or any(z[4:]) or not 1152<=z[3]<=1873:raise Reject('busy')
        pulse=z[3]
        self.phase(self.state['stage'],d9=0)
        logging.info('align center request %d -> %d restore=%d',pulse,target,rollback)
        while pulse!=target:
            if not rollback and not self.allowed():raise Reject('cancel')
            step=pulse+max(-8,min(8,target-pulse))
            if not self.b.center(step):raise Reject('busy')
            z=self.b.align()
            emit('align_center',pulse,step,z[3],int(rollback))
            if z[0]==1 or any(z[4:]) or z[3]!=step:raise Reject('busy')
            pulse=step
            self.phase(self.state['stage'],center=pulse)
            time.sleep(.030)
    def apply(self,pulse):
        self.ramp(pulse)
    def restore(self):
        saved=self.state['saved']
        if saved:
            self.phase('restore_center')
            self.ramp(saved,True)
            if self.b.align()[3]!=saved:raise Reject('restore')
            self.phase('restore_center',center=saved)
            self.verify_signal(saved)
    def save(self,pulse,offset):
        if not self.allowed():raise Reject("cancel")
        prev=dict(center=self.state['saved'],offset=self.state['axis'])
        atomic(PREVIOUS,prev)
        try:
            persist(pulse)
            if self.b.align()[3]!=pulse:raise Reject('save')
            atomic(CAMERA,dict(center=pulse,offset=offset))
        except Exception:
            persist(prev['center'])
            raise Reject('save')
        self.phase('saved',center=pulse,saved=pulse,axis=offset)
    def automatic(self,initial):
        if self.state['saved']!=initial:raise Reject('busy')
        self.m.offset=0
        vision=Vision()
        try:
            self.phase('check',n=0,yaw=None,k=0,measured=0)
            for i in range(65):
                if not self.allowed():raise Reject('cancel')
                if len(self.m.frames)>=10 and now()-self.m.frames[-1][0]<.16:break
                time.sleep(.03)
            self.m.check()
            vision.process([self.m.frames[-1][1]])
            history=[]
            pulse=initial
            for n in range(1,MAX_RUNS+1):
                self.phase('adjust',n=n)
                if pulse!=self.state['center']:self.apply(pulse)
                self.m.wait(.38)
                if self.b.align()[3]!=pulse:raise Reject('busy')
                self.verify_signal(pulse)
                self.m.check()
                vision.process([self.m.frames[-1][1]])
                obs=self.m.pair()
                point=evaluate(vision,obs)
                point['travel_front']=sum(obs['forward'])/2
                point['travel_back']=-sum(obs['backward'])/2
                logging.info('alignment result %s',json.dumps(point))
                self.phase("estimate",yaw=point['yaw'],k=point['matches'],measured=point['center'])
                history.append(point)
                pulse=recommendation(history)
                if pulse is None:
                    offset=axis(history)
                    self.phase('saving')
                    self.m.check()
                    self.save(point['center'],offset)
                    return
            raise Reject('convergence')
        finally:vision.close()
    def execute(self,op,arg):
        try:
            p=self.ready()
            self.verify_signal(p)
            if not self.state['saved']:self.phase('idle',saved=p,center=p)
            if op==0:self.phase('idle')
            elif op==4:self.automatic(p)
        except Exception as ex:
            logging.warning("alignment aborted %s",ex)
            why=str(ex) if isinstance(ex,Reject) else 'hardware'
            try:
                if op==4:
                    self.b.align(-1)
                    self.restore()
            except Exception:
                logging.exception('alignment restore unconfirmed')
                why='restore'
                self.phase(why,center=0)
            self.phase(why)
            emit('align_end',self.state['saved'],self.state['center'],self.state['n'])
        finally:self.phase(self.state['stage'],busy=False)
    def close(self):
        self.cancel.set()
        if self.worker:self.worker.join()
        try:
            if self.state['saved'] and self.state['center']!=self.state['saved']:self.restore()
        except Exception:logging.exception('alignment restore failed')
