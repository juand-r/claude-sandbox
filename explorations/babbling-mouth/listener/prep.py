"""LibriSpeech (parquet) + forced alignments (TextGrid zip) -> memory-mapped log-mel features and frame labels.
usage: prep.py DATA_DIR OUT_DIR SPLIT WORKER NWORKERS"""
import io, re, sys, zipfile, json
import numpy as np, pyarrow.parquet as pq, soundfile as sf, torch, glob
from ears import logmel, phone_id
torch.set_num_threads(1)
data, out, split, w, nw = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
z = zipfile.ZipFile(f"{data}/librispeech_alignments.zip")
names = {n.rsplit("/", 1)[1][:-9]: n for n in z.namelist() if n.startswith(split + "/") and n.endswith(".TextGrid")}
IV = re.compile(r'xmin = ([\d.]+)\s*\n\s*xmax = ([\d.]+)\s*\n\s*text = "([^"]*)"')
feats, labs, meta, pos = [], [], [], 0
for f in sorted(glob.glob(f"{data}/libri/{split}-*.parquet"))[w::nw]:
    pf = pq.ParquetFile(f)
    for g in range(pf.num_row_groups):
        for r in pf.read_row_group(g, columns=["audio", "id", "speaker_id"]).to_pylist():
            if r["id"] not in names:
                continue
            tg = z.read(names[r["id"]]).decode("utf8")
            tiers = tg.split("item [")
            phones = [t for t in tiers if 'name = "phones"' in t][0]
            words = [t for t in tiers if 'name = "words"' in t][0]
            x, sr = sf.read(io.BytesIO(r["audio"]["bytes"]), dtype="float32")
            m = logmel(x[None])[0].numpy().astype(np.float16)
            T = m.shape[1]
            y = np.full(T, -1, np.int8)
            ph = []
            for a, b, p in IV.findall(phones):
                a, b = float(a), float(b)
                y[int(round(a * 100)):int(round(b * 100))] = phone_id(p)
                ph.append((round(a, 3), round(b, 3), p))
            wd = [(round(float(a), 3), round(float(b), 3), t) for a, b, t in IV.findall(words)]
            feats.append(m.T); labs.append(y)
            meta.append(dict(id=r["id"], spk=int(r["speaker_id"]), start=pos, n=T, phones=ph, words=wd)); pos += T
np.save(f"{out}/{split}.{w}.feat.npy", np.concatenate(feats)); np.save(f"{out}/{split}.{w}.lab.npy", np.concatenate(labs))
json.dump(meta, open(f"{out}/{split}.{w}.meta.json", "w"))
print(split, w, len(meta), pos)
