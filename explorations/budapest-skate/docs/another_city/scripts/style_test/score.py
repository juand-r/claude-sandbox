import sys,collections
sys.path.insert(0,'/home/user/claude-sandbox/.claude/worktrees/wf_4a14570f-664-4/explorations/budapest-skate/pipeline')
import packlib as P, lab
def score(style,want,show=False):
    c=collections.Counter((w[0],style[i]) for i,w in want.items() if i in style)
    n=sum(c.values()); r=sum(v for (a,b),v in c.items() if a==b)
    if show:
        st=sorted({a for a,_ in c}|{b for _,b in c}); print('%16s'%'photo\\rule',*[x[:7].rjust(7) for x in st])
        for a in st:
            q=[c[(a,b)] for b in st]
            if sum(q): print(a.rjust(16),*[str(x or '.').rjust(7) for x in q],sum(q),'%.0f%%'%(100*c[(a,a)]/sum(q)))
    return r,n
if __name__=='__main__':
    bs={b['id']:b for b in P.load('buildings.pkl')}
    w=lab.labels(); print(len(w), 'missing',[i for i in w if i not in bs][:5])
    print(score({i:b['style'] for i,b in bs.items()},w,True))
