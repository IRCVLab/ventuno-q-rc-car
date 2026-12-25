"""Session-scoped, owner-only UNIX socket. SSH carries the frames to the inference PC."""
import fcntl,os,select,socket,struct,sys
from pathlib import Path

ROOT=Path.home()/'.local/share/ventuno-fpv'
ENDPOINT=ROOT/'agent.sock'
FRAME=struct.Struct('!I')
REPLY=struct.Struct('!Bbb32s')

def receive(conn,n):
    buf=bytearray()
    while len(buf)<n:
        b=conn.recv(n-len(buf))
        if not b:raise ConnectionError
        buf.extend(b)
    return bytes(buf)

def exchange(link):
    link.settimeout(3)
    first=True
    while True:
        prefix=receive(link,4)
        size=FRAME.unpack(prefix)[0]
        if (size==0)!=first or size>196608:raise ValueError('invalid frame')
        first=False
        sys.stdout.buffer.write(prefix+receive(link,size))
        sys.stdout.buffer.flush()
        out=sys.stdin.buffer.read(REPLY.size)
        if len(out)!=REPLY.size:raise EOFError
        link.sendall(out)

def main():
    os.umask(0o077)
    ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (ROOT/'relay.lock').open('ab') as lock, socket.socket(socket.AF_UNIX) as server:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        ENDPOINT.unlink(missing_ok=True)
        server.bind(str(ENDPOINT))
        try:
            server.listen(1)
            sys.stdout.buffer.write(b'VAI1');sys.stdout.buffer.flush()
            while True:
                ready=select.select([server,sys.stdin.buffer],[],[])[0]
                if sys.stdin.buffer in ready:break
                conn,_=server.accept()
                with conn:
                    try:exchange(conn)
                    except (ConnectionError,socket.timeout,ValueError):pass
        finally:ENDPOINT.unlink(missing_ok=True)
if __name__=='__main__':main()
