"""The chorale "Brich an, o schones Morgenlicht" (J. S. Bach, Christmas Oratorio BWV 248, no. 12) with John Troutbeck's
English words, as a list of sung syllables for each voice.

The notes come from the score collection that ships with music21 (bach/bwv248.12-2). The English text has the same
number of syllables per line as the German one, so each syllable takes the place of its German counterpart.
usage: score.py -> chorale.json"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))

# syllables with their phonemes, one per place in the melody; the vowel starts on the beat
LINES = [
    "Break:B R EY K|forth:F AO R TH|O:OW|beau-:B Y UW|teous:T Y AX S|heav'n-:HH EH V N|ly:L IY|light:L AY T",
    "and:AE N D|ush-:AH SH|er:ER|in:IH N|the:DH AX|morn-:M AO R N|ing.:IH NG",
    "O:OW|shep-:SH EH P|herds,:ER D Z|shrink:SH R IH NG K|not:N AA T|with:W IH DH|af-:AX|fright,:F R AY T",
    "but:B AH T|hear:HH IY R|the:DH IY|an-:EY N|gel's:JH AX L Z|warn-:W AO R N|ing.:IH NG",
    "This:DH IH S|child,:CH AY L D|now:N AW|weak:W IY K|in:IH N|in-:IH N|fan-:F AX N|cy,:S IY",
    "our:AW R|con-:K AA N|fi-:F IH|dence:D AX N S|and:AE N D|joy:JH OY|shall:SH AE L|be,:B IY",
    "the:DH AX|pow'r:P AW R|of:AH V|Sa-:S EY|tan:T AX N|break-:B R EY K|ing,:IH NG",
    "our:AW R|peace:P IY S|e-:IH|ter-:T ER|nal:N AX L|mak-:M EY K|ing.:IH NG"]
PLACES = [[0, 1, 2, 3, 4, 5, 6, 7], [8, 9, 10, 11, 12, 13, 15]]             # beats on which the syllables of lines 1 and 2 start
PLACES += PLACES + [list(range(16, 24)), list(range(24, 32)), [32, 33, 34, 35, 36, 37, 39], [40, 41, 42, 43, 44, 45, 47]]
SHIFT = {("Alto", 6, 3): 35.5, ("Alto", 6, 4): 36.5}                       # the alto is off the beat here
ENDS = [8, 16, 8, 16, 24, 32, 40, 48]
VOICES = ["Soprano", "Alto", "Tenor", "Bass"]


def build():
    from music21 import corpus
    s = corpus.parse("bach/bwv248.12-2"); out = {}
    for p in s.parts:
        notes = [(float(n.offset), float(n.quarterLength), n.pitch.midi) for n in p.flatten().notes]; voice = []
        assert notes[-1][0] + notes[-1][1] == 48 and all(abs(a[0] + a[1] - b[0]) < 1e-6 for a, b in zip(notes, notes[1:])), "gap in " + p.partName
        for li, line in enumerate(LINES):
            syl = [x.split(":") for x in line.split("|")]; pl = [SHIFT.get((p.partName, li, k), b) for k, b in enumerate(PLACES[li])]; assert len(syl) == len(pl), (li, len(syl), len(pl))
            for k, ((word, ph), a) in enumerate(zip(syl, pl)):
                b = pl[k + 1] if k + 1 < len(pl) else ENDS[li]
                tune = [[max(t, a) - a, min(t + d, b) - max(t, a), m] for t, d, m in notes if t < b - 1e-6 and t + d > a + 1e-6]; assert abs(sum(q[1] for q in tune) - (b - a)) < 1e-6
                voice.append(dict(line=li, word=word, phones=ph.split(), beat=a, beats=b - a, tune=tune, last=k == len(pl) - 1))
        out[p.partName] = voice
    return out


if __name__ == "__main__":
    d = build(); json.dump(dict(title="Break forth, O beauteous heavenly light", composer="J. S. Bach, BWV 248 no. 12", words="John Troutbeck", voices=d), open(f"{HERE}/chorale.json", "w"))
    for v in VOICES: print(v, len(d[v]), "syllables, range", min(q[2] for s in d[v] for q in s["tune"]), "to", max(q[2] for s in d[v] for q in s["tune"]), d[v][3], sep=" ")
