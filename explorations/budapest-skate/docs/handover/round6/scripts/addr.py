import sys; sys.path.insert(0,'.')
import packlib as P, re
bs=[b for b in P.load("buildings.pkl") if b["zone"]=="core"]
for q in sys.argv[1:]:
    st,_,num=q.rpartition(" ")
    L=[b for b in bs if b["street"]==st and re.match(rf"^{num}(\D|$)",str(b["number"]))] or [b for b in bs if b["street"]==st and re.match(r"^\d+",str(b["number"])) and abs(int(re.match(r"^\d+",str(b["number"]))[0])-int(re.match(r"\d+",num)[0]))<=4]
    print(q,"->","; ".join(f'{b["id"]} nr {b["number"]} {b["style"]} {b["levels"]}st eave {b["eave"]:.0f} {round(b["poly"].area)}m2 {b["name"] or ""} {b["landmark"] or ""}' for b in sorted(L,key=lambda b:str(b["number"]))[:6]))
