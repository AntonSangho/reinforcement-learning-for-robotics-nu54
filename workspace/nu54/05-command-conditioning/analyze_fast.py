import numpy as np, sys
rows=[]
for l in open(sys.argv[1]):
    p=l.split()
    if len(p)==9 and p[0].isdigit(): rows.append([float(x) for x in p])
a=np.array(rows); print(a.shape)
pitch,rate,al,ar,vl,vr,dl,dr=a[:,1]/1000,a[:,2]/1000,a[:,3]/1000,a[:,4]/1000,a[:,5]/100,a[:,6]/100,a[:,7],a[:,8]
def spec(x,name):
    x=x-x.mean(); f=np.fft.rfftfreq(len(x),0.005); P=np.abs(np.fft.rfft(x*np.hanning(len(x))))**2
    idx=np.argsort(P[1:])[::-1][:3]+1
    print(f"{name:8} sd {x.std():.3f}  peaks Hz:", ", ".join(f"{f[i]:.1f}" for i in idx))
for x,n in [(pitch,'pitch'),(rate,'rate'),(al,'act_l'),(ar,'act_r'),((al+ar)/2,'act_avg'),(vl,'vel_l')]: spec(x,n)
d=np.diff(al); print('act_l step flips %:', round(float(np.mean(d[1:]*d[:-1]<0))*100), ' mean|dact_l| per step', round(float(np.abs(d).mean()),3))
print('act_l range', al.min(), al.max(), ' |act|>1 frac', float(np.mean(np.abs(al)>1)))
print('corr act_l,act_r', round(float(np.corrcoef(al,ar)[0,1]),2), ' act_l,rate', round(float(np.corrcoef(al,rate)[0,1]),2), ' act_l,pitch', round(float(np.corrcoef(al,pitch)[0,1]),2))
print('dtick l', {int(k):int((dl==k).sum()) for k in np.unique(dl)}, ' vel_l distinct', len(np.unique(vl)))
for lag in range(0,7):
    print('lag',lag*5,'ms corr act_l(t)->rate(t+lag)', round(float(np.corrcoef(al[:len(al)-lag], rate[lag:])[0,1]),2))
print(a[:10].astype(int))
