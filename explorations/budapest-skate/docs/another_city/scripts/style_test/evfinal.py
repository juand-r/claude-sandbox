"""final numbers: rules as committed; neighbours' evidence only from the houses that were read before this round"""
from base import *
import pickle
bad=set(json.load(open('bad_test.json'))+json.load(open('bad_dev.json')))
all_=R.seen_houses(); new=(set(test)|set(dev))-set()
import subprocess
old_ids={l.split('|')[0] for l in subprocess.run(['git','-C','/home/user/claude-sandbox/.claude/worktrees/wf_4a14570f-664-4','show','558fdd1b:explorations/budapest-skate/pipeline/facades_ref/seen_colours.txt'],capture_output=True,text=True,check=True).stdout.splitlines()[1:]}
print('read before',len(old_ids),'all',len(all_))
R.seen_houses=lambda:{i:v for i,v in all_.items() if i in old_ids}
known=BS.seen_styles(pieces); r=BS.build(pieces,shape,sources,guess,known,own=False); pickle.dump(r,open('final.pkl','wb'))
old=pickle.load(open('/home/user/budapest-build/buildings_cache/style.pkl','rb'))
sets={'seen':{i:all_[i]['style'] for i in old_ids},'dev':{i:v[0] for i,v in dev.items() if i not in bad and i not in old_ids},'test':{i:v[0] for i,v in test.items() if i not in bad and i not in old_ids and i not in dev}}
for n,w in sets.items():
    ks=[(at(i),s) for i,s in w.items() if at(i) is not None]
    for m,st in (('old',old['style']),('new',r['style'])): print(n,m,sum(st[k]==s for k,s in ks),len(ks))
    print(n,'pair: only old right',sum(old['style'][k]==s!=r['style'][k] for k,s in ks),'only new right',sum(r['style'][k]==s!=old['style'][k] for k,s in ks))
