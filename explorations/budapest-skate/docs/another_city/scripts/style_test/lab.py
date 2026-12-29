"""labels of the test photographs -> {osm id: (style letter, colour letter)}"""
import json
order=json.load(open('/tmp/claude-0/s/116568036333/scratchpad/r5houses/order.json'))
L=dict(e='eclectic',s='secession',b='baroque',m='modern30',c='socreal',f='slab60',g='slab60',p='panel',r='new_res',o='new_office',v='villa',h='house',i='industrial_brick',k='church',l='palace',q='industrial_shed',z='box')
def labels(path='lab0.txt',lo=0,hi=10**6):
    out={}
    for line in open('/tmp/claude-0/s/116568036333/scratchpad/r5houses/'+path):
        a=line.split()
        if not a: continue
        assert len(a)==36,(a[0],len(a))
        for k,x in enumerate(a[1:],int(a[0])):
            if x!='x' and lo<=k<hi: out.setdefault(order[k][0],(L[x[0]],x[1],x[0],k))
    return out
