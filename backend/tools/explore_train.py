import sys,json,numpy as np,glob,hashlib
from collections import Counter,defaultdict
import tools.train_tagger as tt
from app.analysis.classify import Classifier,choose
from app.analysis.taxonomy import TAXONOMY
def load(n):
    R=[];V=[]
    for f in sorted(glob.glob(f'/tmp/vec/**/{n}-*.npz',recursive=True)):
        z=np.load(f); r=json.loads(str(z['rows'])); R+=r; V.append(z['vectors'])
    return R,np.concatenate(V)
TR,TV=load('train'); MR,MV=load('made'); SR,SV=load('scored'); WR,WV=load('words')
W={tuple(l):v for l,v in zip(WR,WV)}
RARE={('Bass','808/Sub'),('Bass','Synth Bass'),('Synth','Pluck'),('Synth','Stab/Chord'),('Drums','Tom'),('FX','Riser'),('FX','Sweep')}
scored_files={s['file'] for s in SR}; test_auth={s['author'] for s in SR if s['split']=='test'}
fold=lambda a:int(hashlib.sha256(a.encode()).hexdigest(),16)%3
def fit(rows,vecs,made=0,tune=None,steps=400):
    tt.STEPS=steps
    X=list(vecs);L=[(r[4],r[5]) for r in rows]
    if made:
        keep=[i for i,m in enumerate(MR) if int(m[0].split('/')[-1])<made and m[2] in ONLY]; X+=[MV[i] for i in keep]; L+=[(MR[i][1],MR[i][2]) for i in keep]
    for s,v in tune or []: X+=[v]*3; L+=[(s['category'],s['sub_category'])]*3
    return Classifier(tt.train(np.array(X,dtype=np.float32),L,W))
def score(C,items):
    """items: (cat,sub,vector)"""
    cat=Counter();sub=defaultdict(Counter)
    for c,s,v in items:
        g=C.classify(v); cat[g.category==c]+=1
        if s: sub[c,s][('right' if (g.category,g.sub_category)==(c,s) else f'{g.category}/{g.sub_category}')]+=1
    return cat,sub

part=int(sys.argv[1])
print("ROWS",len(TR),len(MR),len(SR))
ok=[i for i,r in enumerate(TR) if r[1] not in scored_files and r[3] not in test_auth]
tune=[(s['category'],s['sub_category'],SV[i]) for i,s in enumerate(SR) if s['split']=='tune' and s['category']]
BASS={'808/Sub','Synth Bass'}; SYN=BASS|{'Pluck','Stab/Chord'}; UP=SYN|{'Riser'}
CONFIGS=[(30,BASS),(60,BASS),(60,SYN),(60,UP),(60,UP|{'Sweep'}),(120,UP),(30,UP),(120,SYN)]
made,ONLY=CONFIGS[part]; tt.FREEDOM_OF_CATEGORIES,tt.FREEDOM_OF_TYPES=5.0,.3
cat,sub,tcat,tsub=Counter(),defaultdict(Counter),Counter(),defaultdict(Counter)
for f in range(3):
    rows=[i for i in ok if fold(TR[i][3])!=f]; held=[i for i in ok if fold(TR[i][3])==f]
    C=fit([TR[i] for i in rows],TV[rows],made)
    a,b=score(C,[(TR[i][4],TR[i][5],TV[i]) for i in held]); cat+=a
    for k,v in b.items(): sub[k]+=v
    if f==0:
        tcat,tsub=score(C,tune)
tot=lambda s:(sum(v['right'] for v in s.values()),sum(sum(v.values()) for v in s.values()))
print("@@",CONFIGS[part],"held category",cat[True],sum(cat.values()),"type",tot(sub),"| tune category",tcat[True],sum(tcat.values()),"type",tot(tsub))
for name,s in (("held",sub),("tune",tsub)):
    for k in sorted(s): 
        n=sum(s[k].values()); print("@@",part,0,name,k,f"{s[k]['right']}/{n}", [x for x in s[k].most_common(5) if x[0]!='right'][:3] if k in RARE else '')
_,m=score(C,[(r[1],r[2],MV[i]) for i,r in enumerate(MR) if int(r[0].split('/')[-1])>=150]); print('@@ made',part,{k[1]:(v['right'],sum(v.values())) for k,v in m.items()})
