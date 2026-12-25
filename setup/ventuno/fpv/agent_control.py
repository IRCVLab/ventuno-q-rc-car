"""AI requests are leased by fresh app commands. The inference thread never drives."""
from pathlib import Path
import logging,queue,socket,struct,threading,time

ENDPOINT=Path.home()/'.local/share/ventuno-fpv/agent.sock'
FRAME=struct.Struct('!I')
REPLY=struct.Struct('!Bbb32s')
FRESH=.20
LOCAL=(Path.home()/".local/share/ventuno-ai/current/preview_v2").exists()

def recv(s,n):
    data=bytearray()
    while len(data)<n:
        chunk=s.recv(n-len(data))
        if not chunk:raise ConnectionError
        data.extend(chunk)
    return bytes(data)

class Agent:
    def __init__(self):
        self.frames=queue.Queue(1)
        self.view=1
        self.preview=None
        self.reason=b""
        self.next_view=0.
        self.stop=threading.Event()
        self.result=(1,0,0,b'',0.)
        self.start=time.monotonic()
        self.sock=None
        threading.Thread(target=self.worker,daemon=True,name='ai-inference').start()
    def close(self):
        self.stop.set()
        sock=self.sock
        if sock:
            try:sock.shutdown(socket.SHUT_RDWR)
            except OSError:pass
    def offer(self,frame):
        if self.stop.is_set() or not frame:return
        try:self.frames.get_nowait()
        except queue.Empty:pass
        self.frames.put_nowait((time.monotonic(),frame))
    def worker(self):
        try:
            with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as conn:
                self.sock=conn
                conn.settimeout(35)
                conn.connect(str(ENDPOINT))
                conn.sendall(FRAME.pack(0x565132 if LOCAL else 0))
                state,_,_,tag=REPLY.unpack(recv(conn,REPLY.size))
                if state!=1:raise ValueError
                tag=tag.rstrip(b'\0')
                self.result=(1,0,0,tag,0.)
                live=False
                conn.settimeout(2)
                while not self.stop.is_set():
                    try:at,jpg=self.frames.get(timeout=.4)
                    except queue.Empty:
                        if live:raise TimeoutError
                        continue
                    if time.monotonic()-at>FRESH:
                        if live:raise TimeoutError
                        continue
                    mode=self.view if LOCAL and at>=self.next_view else 0
                    if mode:self.next_view=at+(.115 if mode<=3 else .15)
                    conn.sendall(FRAME.pack((mode<<24)|len(jpg))+jpg)
                    state,power,turn,current=REPLY.unpack(recv(conn,REPLY.size))
                    if LOCAL:
                        n=FRAME.unpack(recv(conn,4))[0]
                        if n>16384:raise ValueError('invalid preview')
                        if n:self.preview=(at,mode,recv(conn,n))
                    if state not in (1,2) or not 0<=power<=100 or abs(turn)>100 or current.rstrip(b'\0')!=tag:raise ValueError
                    if state==2:
                        if time.monotonic()-at>FRESH:raise TimeoutError
                        live=True
                        self.result=state,power,turn,tag,at
                    elif live:raise ValueError
        except (OSError,ValueError,struct.error) as exc:
            if not self.stop.is_set():logging.warning("AI input fault: %s",type(exc).__name__)
            self.reason=b"INFERENCE" if self.result[3] else b"SERVICE"
            self.result=(4 if self.result[3] else 3,0,0,b'',0.)
    def command(self,now,limit):
        state,power,turn,tag,at=self.result
        if self.stop.is_set() or (state==2 and now-at>FRESH) or (state==1 and now-self.start>40):
            state=4
            self.reason=self.reason or b"STALE"
        if state>=3:
            logging.warning("AI stop %s age %.3fs",self.reason,now-at if at else 0.)
            tag=self.reason
            self.close()
        if state!=2:power=turn=0
        return (min(power,limit),turn),bytes([state])+tag
