import time, urllib.request
from concurrent.futures import ThreadPoolExecutor
from sources import _FILES
u=_FILES["FSL10K.zip"].url
def one(s,n=4<<20):
    r=urllib.request.urlopen(urllib.request.Request(u,headers={"Range":f"bytes={s}-{s+n-1}"}),timeout=60); return len(r.read())
p=3*10**9
for k in (1,4,8,4,8):
    t=time.time()
    with ThreadPoolExecutor(k) as x: tot=sum(x.map(one,[p+i*(4<<20) for i in range(k*3)]))
    p+=k*3*(4<<20); print("parallel",k,round(tot/1e6/(time.time()-t),2),"MB/s",flush=True)
