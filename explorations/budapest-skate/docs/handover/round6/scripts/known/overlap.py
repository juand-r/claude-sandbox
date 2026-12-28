"""Buildings of the city that overlap my models and are not replaced by any model."""
import sys, json, math, pickle, glob
P='/home/user/claude-sandbox/explorations/budapest-skate/pipeline'; sys.path[:0]=[P]
import numpy as np, shapely, container
from shapely.strtree import STRtree
B=pickle.load(open('/home/user/budapest-build/buildings.pkl','rb')); B=[b for b in B if b['zone']=='core']
T=STRtree([b['poly'] for b in B]); D='/tmp/claude-0/s/116568036333/scratchpad/r6/known/city/models/'; BASE='/home/user/claude-sandbox/explorations/budapest-skate/web/data/landmarks/'; gone=set()
for f in glob.glob(D+'*.json')+glob.glob(BASE+'*.json'):
    d=json.load(open(f))
    if 'place' in d: gone|=set(d['place']['replaces'])
for nm in sys.argv[1:]:
    m,a=container.read(D+nm+'.bin'); pl=m['place']; v=a['v1'].astype(float)[:,:3]*m['unit']; x,y=v[:,0],-v[:,2]
    fr=math.radians((180-pl['yaw'])%360); X=pl['x']-math.cos(fr)*x-math.sin(fr)*y; Y=-pl['z']+math.sin(fr)*x-math.cos(fr)*y
    t=np.column_stack([X,Y])[a['i1'].reshape(-1,3)]
    p,q=t[:,1]-t[:,0],t[:,2]-t[:,0]; e=np.abs(p[:,0]*q[:,1]-p[:,1]*q[:,0]); t=t[e>0.02]
    g=shapely.union_all(shapely.make_valid(shapely.polygons(t)),grid_size=0.01)
    print(nm,'plan',round(g.area),'m2')
    for i in T.query(g):
        b=B[i]; s=shapely.area(shapely.intersection(b['poly'],g))
        if s>1.0 and b['id'] not in gone and b['id'].split('/')[0] not in gone:
            print('   ',b['id'],b['use'],b['style'],'eave',b['eave'],'min_h',b['min_h'],'area',round(b['poly'].area),'overlap',round(s,1),b['name'],'at',np.round([b['poly'].centroid.x,b['poly'].centroid.y]).tolist())
