"""Shape random prompts with HarfBuzz and require the font to write exactly what the plain-Python model writes."""
import sys, random, time, uharfbuzz as hb
from fontTools.ttLib import TTFont
import corpus as C, model as M
P = sys.argv[1]; ft = TTFont(P); names = ft.getGlyphOrder(); face = hb.Face(open(P, "rb").read())
def text(n):
    if n == "this": return " this"
    if n[0] == "w": return " " + C.VOCAB[int(n[1:])]
    if n[0] == "p": return next(w[1:] for w in C.VOCAB if w[0] == "@" and w[1:] and "p%04X" % ord(w[1]) == n)
    return (" " if n[-1] == "1" else "") + chr(int(n[1:5], 16))
vis = set(ft["COLR"].ColorLayers)
def shape(t, more=0):
    f = hb.Font(face); f.set_variations({"MORE": more}); b = hb.Buffer(); b.add_str(t); b.guess_segment_properties(); hb.shape(f, b, {})
    return b
def written(b): return "".join(text(names[i.codepoint]) for i in b.glyph_infos if names[i.codepoint] in vis).split()
if __name__ == "__main__":
    rng = random.Random(7); bad = 0; worst = 0; N = 400
    for i in range(N):
        t = C.prompt(rng, rng.choice(C.NAMES)); t = t[:rng.randint(1, len(t))]
        if i % 4 == 0: t = "".join(rng.choice("abcXYZ 09'.,!? ") for _ in range(rng.randint(1, 45)))
        more = rng.choice([0, 0, 1, 17, 240]); t0 = time.time(); b = shape(t, more); worst = max(worst, time.time() - t0)
        want = " ".join(M.slop(t, more)).split(); got = written(b)
        wide = sum(p.x_advance for p in b.glyph_positions); typed = sum(ft["hmtx"][ft.getBestCmap()[ord(c)]][0] for c in t)
        # every wrapped line must start at the left edge of the typed text (measured up to 32 em)
        x, edges = 0, []
        for g, p in zip(b.glyph_infos, b.glyph_positions):
            if names[g.codepoint][:2] == "nl" and names[g.codepoint][2:].isdigit(): edges.append(x + p.x_offset)
            x += p.x_advance
        if want != got or wide != typed or any(e != 0 for e in edges if typed < 32000):
            bad += 1
            if bad < 4: print(repr(t), more, wide, typed, "\n want", " ".join(want)[:200], "\n got ", " ".join(got)[:200])
    print(f"{N-bad}/{N} prompts match the model exactly; slowest {worst*1000:.0f} ms")
    sys.exit(bad > 0)
