import time, urllib.request, collections
from sources import _FILES
u=_FILES["FSL10K.zip"].url
def one(s,n):
    t=time.time()
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,headers={"Range":f"bytes={s}-{s+n-1}"}),timeout=60); a=time.time()-t; d=r.read(); return a,time.time()-t,len(d),{k:v for k,v in r.headers.items() if "ate" in k.lower() or "retry" in k.lower()}
    except Exception as e: return time.time()-t,repr(e),getattr(e,"headers",None) and dict(e.headers)
for n in (4<<20,32<<20):
    for i in range(6): print(n>>20,"MB",one(10**9+i*n,n),flush=True)
t=time.time(); c=collections.Counter()
for i in range(50):
    x=one(2*10**9+i*1000,1000); c[str(x[1])[:60] if isinstance(x[1],str) else "ok"]+=1
print("50 tiny",time.time()-t,c,x)
