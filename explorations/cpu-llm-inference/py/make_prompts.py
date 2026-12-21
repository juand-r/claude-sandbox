"""Speed-benchmark prompts: the 5x10 SpecForge prompts published with lfm3-metal -> results/speed_prompts.json"""
import json, sys
from chat import Chat
SRC = sys.argv[1]
c, out = Chat(), []
for s in ["math500", "gsm8k", "humaneval", "mbpp", "mtbench"]:
    for line in open(f"{SRC}/{s}.jsonl"):
        q = json.loads(line)
        if "raw" in q:  # few-shot text: the last question is the user turn (same rule as the reference)
            msgs = [{"role": "user", "content": q["raw"].rsplit("Question:", 1)[1].rsplit("Answer:", 1)[0].strip()}]
        else:
            msgs = ([{"role": "system", "content": q["system"]}] if q.get("system") else []) + [{"role": "user", "content": q["turns"][0]}]
        out.append({"id": q["id"], "set": s, "ids": c.encode(msgs)})
json.dump(out, open("results/speed_prompts.json", "w"))
print(len(out), "prompts, lengths", [len(o["ids"]) for o in out]); print(repr(c.render(msgs)[:300])); print(repr(c.render(msgs)[-120:]))
