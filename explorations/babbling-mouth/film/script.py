"""Write the scenes of the film from the settings of the page, so that both show the same stages and the same results.
usage: script.py OUT.json        (then: node film.mjs OUT.json film.mp4 FFMPEG)
Reads page/settings.json (stages, bodies), page/data (made by page/data.py; the choir needs data/choir_tracks.json) and evaluate/results/exam.json."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); V = json.load(open(ROOT + "/page/data/voice.json"))
FIRST = "Hello. I am learning how to speak."; last = V["stages"][-1]["plans"]
S = [dict(kind="card", title="A mouth that learned to talk by babbling", note="Every sound is computed from air and tissue. There is no recorded voice.", seconds=3.6),
     dict(kind="babble", file="../page/data/babble.json", title="At first it moves at random", note="A listener says what each noise sounds like to it")]
S += [dict(kind="say", plans=s["plans"], text=FIRST, title=s.get("film", s["name"]), note=s.get("filmnote", s.get("note", ""))) for s in V["stages"] if s.get("plans")]
S += [dict(kind="say", plans=last, text=t, title="A sentence it has never practised" if i == 0 else "Another one", note="") for i, t in enumerate(V["film"]["sentences"])]
own = {b["id"]: b.get("plans", last) for b in V["bodies"]}                      # a throat that has practised uses its own movements
S += [dict(kind="say", plans=own[b], body=b, text=t, title=title, note=note) for b, t, title, note in V["film"]["bodies"]]
S += [dict(kind="choir", title="The same skill, singing Bach", wav=ROOT + "/page/data/choir.wav", **{"from": V["film"]["choir"][0], "to": V["film"]["choir"][1]})]
if os.path.exists(ROOT + "/evaluate/results/exam.json"):
    e = json.load(open(ROOT + "/evaluate/results/exam.json"))["results"]["mouth_medium.en"]
    S.append(dict(kind="card", title=f"{round(100 * (1 - e['wer']))} of 100 words understood", note="by a speech recogniser it had never met, in 190 sentences it had never practised", seconds=4.5))
json.dump(S, open(sys.argv[1], "w"), indent=1); print(len(S), "scenes")
