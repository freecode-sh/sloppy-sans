"""Compile the reader and writer into an OpenType font. No code runs: everything below becomes GSUB/GPOS rules.

Typed characters stay ordinary glyphs. All the machinery (neuron states, dice, counters) is made of invisible
zero-width marks, and the slop itself is visible marks chained off the last typed letter, so the caret never moves.
Rules run left to right and see what earlier rules just wrote, which is what lets a font remember anything.
"""
import sys, math, pathlib
import uharfbuzz as hb
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables import otTables as ot
from fontTools.otlLib import builder as B
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools import subset
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.colorLib.builder import buildCOLR, buildCPAL
import corpus as C, model as M
SRC, OUT = sys.argv[1], sys.argv[2]
UNIT, MEASURE, LEADING, BONUS = 20, 54, 1400, 240      # 1/1000 em; line length in half-ems; line gap; axis maximum
m = M.tables(); NONE = len(M.TOP) - 1

# ---- base font -------------------------------------------------------------------------------------------------
f = instantiateVariableFont(TTFont(SRC), {"wght": 450, "opsz": 20})
o = subset.Options(); o.layout_features = []; o.notdef_outline = True; o.name_IDs = ["*"]; o.hinting = False
s = subset.Subsetter(o); s.populate(unicodes=[*range(32, 127), *range(160, 256), 0x2018, 0x2019, 0x201c, 0x201d, 0x2013, 0x2014, 0x2026]); s.subset(f)
k = 1000 / f["head"].unitsPerEm; cmap = f.getBestCmap()
import io
kf = instantiateVariableFont(TTFont(SRC), {"wght": 450, "opsz": 20}); kb = io.BytesIO(); kf.save(kb)
hbf = hb.Font(hb.Face(kb.getvalue())); kgs = kf.getGlyphSet(); korder = kf.getGlyphOrder()
def outline(text):
    """Kerned outline of a whole word, scaled to 1000 upm. Returns (glyph, advance)."""
    b = hb.Buffer(); b.add_str(text); b.guess_segment_properties(); hb.shape(hbf, b, {})
    pen, x = TTGlyphPen(None), 0
    for i, p in zip(b.glyph_infos, b.glyph_positions):
        r = DecomposingRecordingPen(kgs); kgs[korder[i.codepoint]].draw(r)
        r.replay(TransformPen(pen, (k, 0, 0, k, (x + p.x_offset) * k, p.y_offset * k))); x += p.x_advance
    return pen.glyph(), round(x * k)

glyphs, adv = {".notdef": outline("\u25a1")[0]}, {".notdef": 600}
typed, char = {}, {}
for u in sorted(cmap):
    g = "t%04X" % u; typed[u] = g; char[g] = chr(u)
    glyphs[g], w = outline(chr(u)); adv[g] = max(UNIT, round(w / UNIT) * UNIT)   # widths snap to 1/50 em so the font can count them
T = list(char); SPACE = adv["t0020"]
marks = []
def mark(n):
    if n not in glyphs: glyphs[n] = TTGlyphPen(None).glyph(); marks.append(n)
    return n
visible = {}                                      # slop glyphs -> their real advance (the font's own advance is 0)
def vis(n, text):
    if n not in visible: mark(n); glyphs[n], visible[n] = outline(text)
    return n

# ---- tiny assembler for lookups --------------------------------------------------------------------------------
lookups, sets, feature = [], [], []
def cov(gl): return B.buildCoverage(set(gl), gid)
def add(kind, subs, see=None, bases=False, main=True, table=None):
    """see = the only marks this lookup notices; bases = whether it also notices typed letters."""
    L = ot.Lookup(); L.LookupType = kind; L.LookupFlag = 0; L.SubTable = subs; L.SubTableCount = len(subs)
    if see is not None:
        L.LookupFlag = 0x10 | (0 if bases else 2); see = frozenset(see)
        if see not in sets: sets.append(see)
        L.MarkFilteringSet = sets.index(see)
    lookups.append(L); i = len(lookups) - 1
    if main: feature.append(i)
    return i
def single(mp, **a): t = ot.SingleSubst(); t.mapping = mp; return add(1, [t], **a)
def multi(mp, **a): t = ot.MultipleSubst(); t.mapping = {g: list(v) for g, v in mp.items()}; return add(2, [t], **a)
def rec(i):
    if i is None: return []
    r = ot.SubstLookupRecord(); r.SequenceIndex = 0; r.LookupListIndex = i; return [r]
def ctx(inp, back=(), ahead=(), do=None):
    """One rule: glyph in `inp`, after `back` (nearest first), before `ahead` -> run lookup `do`."""
    t = ot.ChainContextSubst(); t.Format = 3
    t.BacktrackCoverage = [cov(x) for x in back]; t.InputCoverage = [cov(inp)]; t.LookAheadCoverage = [cov(x) for x in ahead]
    t.BacktrackGlyphCount, t.InputGlyphCount, t.LookAheadGlyphCount = len(back), 1, len(ahead)
    t.SubstLookupRecord = rec(do); t.SubstCount = len(t.SubstLookupRecord); return t
def table(inp, rows):
    """Many rules sharing one input: rows = [(previous glyphs, lookup)] or [((nearest, next), lookup)]; a compact state machine."""
    t = ot.ChainContextSubst(); t.Format = 2; t.Coverage = cov(inp)
    cls, ids = {}, {}
    def klass(gl):
        gl = tuple(gl)
        if gl not in ids:
            ids[gl] = len(ids) + 1
            for g in gl: assert g not in cls; cls[g] = ids[gl]
        return ids[gl]
    rules = []
    for back, do in rows:
        r = ot.ChainSubClassRule(); back = back if isinstance(back, tuple) else (back,)
        r.Backtrack = [klass(b) for b in back]; r.BacktrackGlyphCount = len(back); r.Input = []; r.InputGlyphCount = 1
        r.LookAhead = []; r.LookAheadGlyphCount = 0; r.SubstLookupRecord = rec(do); r.SubstCount = 1; rules.append(r)
    def cd(kl, d): c = kl(); c.classDefs = d; return c
    t.BacktrackClassDef = cd(ot.BacktrackClassDef, cls); t.InputClassDef = cd(ot.InputClassDef, {g: 1 for g in inp})
    t.LookAheadClassDef = cd(ot.LookAheadClassDef, {})
    s = ot.ChainSubClassSet(); s.ChainSubClassRule = rules; s.ChainSubClassRuleCount = len(rules)
    e = None; t.ChainSubClassSet = [e, s]; t.ChainSubClassSetCount = 2; return t

# ---- glyph inventory -------------------------------------------------------------------------------------------
E = {e: mark(f"e{e}") for e in m["E"]}; S = {s_: mark(f"s{s_}") for s_ in m["S"]}
EC = {c: mark("ec_" + c) for c in M.CH}; K = [mark(f"seed{i}") for i in range(64)]; TP = [mark(f"topic{i}") for i in range(NONE)]
for g in "end count more nlK nlT S0 rnd col0 start".split(): mark(g)
RN = [mark(f"rnd{i}") for i in range(M.DICE)]; Q = [mark(f"dice{i}") for i in range(M.R)]
LQ = [mark(f"lq{i}") for i in range(50)]; HQ = [mark(f"hq{i}") for i in range(2)]
LL = {(x, c): mark(f"lo{x}_{c}") for c in (0, 1) for x in range(50)}; HH = [mark(f"hi{i}") for i in range(64)]
COL = [mark(f"col{i}_") for i in range(MEASURE + 40)]; NL = [mark(f"nl{i}") for i in range(MEASURE + 40)]
CQ = [mark(f"cq{i}") for i in range(40)]
LEN = [mark(f"len{i}") for i in range(M.MAXW + 1)]; MS = {p: mark(f"mem{p}") for p in range(1, M.MAXW + 3)}
CP = {(p, a): mark(f"cp{p}_{a}") for p in range(1, M.MAXW + 1) for a in (0, 1)}
MEM = {c: mark("m%04X" % ord(c)) for c in M.WORDCH}
CV = {(c, a): vis(f"c%04X_{a}" % ord(c), c) for c in M.WORDCH for a in (0, 1)}      # a=1 begins a word, a=0 continues it
WORD, TOK = {}, {}
for i, w in enumerate(C.VOCAB):
    TOK[i] = mark(f"tok{i}")
    if w[0] != "@": WORD[i] = vis(f"w{i}", w)
THIS = vis("this", "this"); PUNCT = {w[1:]: vis("p%04X" % ord(w[1]), w[1:]) for w in C.VOCAB if w[0] == "@" and len(w) > 1}
COPY = {w[1:]: mark("copy" + "%04X" % ord((w + " ")[1])) for w in C.VOCAB if w[0] == "@"}
order = list(glyphs); gid = {g: i for i, g in enumerate(order)}
def half(w): return max(1, min(39, round((w + SPACE) / 500)))
wordT = [g for g in T if char[g] in M.WORDCH]; otherT = [g for g in T if char[g] not in M.WORDCH]

# ---- 1. find the end of the text; give every letter its scratch glyphs ------------------------------------------
putend = multi({g: [g, "end"] for g in T}, main=False)
add(6, [ctx(T, ahead=[T]), ctx(T, do=putend)], see=[], bases=True)
def scratch(g):
    a = adv[g] // UNIT; c = char[g].lower()
    return [g, LQ[a % 50], HQ[min(1, a // 50)]] + ([EC[c]] if c in EC else ["nlK", "nlT", E[m["e0"]]])
multi({g: scratch(g) for g in T})
# ---- 2. reader net: one rule per memory state --------------------------------------------------------------------
estep = {e: single({EC[c]: E[m["rec"][i][e]] for i, c in enumerate(M.CH)}, main=False) for e in E}
see = list(E.values()) + list(EC.values())
add(6, [table(EC.values(), [([E[e]], estep[e]) for e in E]), ctx(EC.values(), do=estep[m["e0"]])], see=see)
hashes = {}; tops = {}
for e in E:
    hashes.setdefault(M.hash_(e), []).append(E[e])
    if m["top"][e] < NONE: tops.setdefault(m["top"][e], []).append(E[e])
add(6, [table(["nlK"], [(v, single({"nlK": K[h]}, main=False)) for h, v in hashes.items()]), ctx(["nlK"], do=single({"nlK": K[M.hash_(m["e0"])]}, main=False))], see=[*E.values(), "nlK"])
add(6, [table(["nlT"], [(v, single({"nlT": TP[t]}, main=False)) for t, v in tops.items()])], see=[*E.values(), "nlT"])
# ---- 3. measure what was typed, so new lines can return to its left edge -----------------------------------------
lo = [single({LQ[q]: LL[(x + q) % 50, (x + q) // 50] for q in range(50)}, main=False) for x in range(50)]
add(6, [table(LQ, [((HQ, [LL[x, 0], LL[x, 1]]), lo[x]) for x in range(50)]), ctx(LQ, do=lo[0])], see=LQ + HQ + HH + list(LL.values()))
hi = [single({HQ[q]: HH[min(63, h + q)] for q in range(2)}, main=False) for h in range(65)]
add(6, [table(HQ, [(([LL[x, c] for x in range(50)], [HH[h]]), hi[h + c]) for h in range(64) for c in (0, 1)]), ctx(HQ, do=hi[0])], see=LQ + HQ + HH + list(LL.values()))
# ---- 4. remember the last word -----------------------------------------------------------------------------------
subs = []
for t in range(3):
    for n in range(M.MAXW, 0, -1):
        subs.append(ctx(["end"], back=[otherT] * t + [wordT] * n, do=multi({"end": [LEN[n]] + [MS[n + t]] * n + ["count"]}, main=False)))
subs.append(ctx(["end"], do=multi({"end": [LEN[0], "count"]}, main=False)))
add(6, subs, see=["end"], bases=True)
anyg = T + list(MEM.values()); byc = {c: single({MS[p]: MEM[c] for p in MS}, main=False) for c in M.WORDCH}
tc = {c: typed[ord(c)] for c in M.WORDCH}
add(6, [ctx([MS[p]], back=[anyg] * (p - 1) + [[tc[c], MEM[c]]], do=byc[c]) for p in MS for c in M.WORDCH], see=[*MS.values(), *MEM.values()], bases=True)
# ---- 5. the more you type the more it writes; the MORE axis adds extra --------------------------------------------
reel = lambda n: {"count": ["col0", "start", "S0"] + ["rnd"] * n + ["more"]}
add(6, [ctx(["count"], back=[T] * n, do=multi(reel(n * M.PER_CHAR), main=False)) for n in range(M.CAP, 0, -1)], see=["count"], bases=True)
BONUSAT = len(feature); bonus = [multi({"more": ["rnd"] * n}, main=False) for n in range(1, BONUS + 1)]
add(6, [table(["col0"], [([HH[h]], single({"col0": COL[min(len(COL) - 1, 2 * h + 1)]}, main=False)) for h in range(64)])], see=HH + ["col0"])
# ---- 6. dice ------------------------------------------------------------------------------------------------------
roll = [single({"rnd": RN[M.rnd(i)]}, main=False) for i in range(M.DICE)]
add(6, [table(["rnd"], [([RN[i]] + K[i:i + 1], roll[i]) for i in range(M.DICE)]), ctx(["rnd"], do=roll[0])], see=RN + K + ["rnd"])
single({RN[i]: Q[i * M.R // M.DICE] for i in range(M.DICE)})
# ---- 7. writer: state + die -> word + next state, for as long as there are dice --------------------------------
add(6, [table(["S0"], [([TP[t]], single({"S0": S[m["s0"][t]]}, main=False)) for t in range(NONE)]), ctx(["S0"], do=single({"S0": S[m["s0"][NONE]]}, main=False))], see=TP + ["S0"])
wstep = {s_: multi({Q[r]: [TOK[m["word"][s_][r]], S[m["nxt"][s_][r]]] for r in range(M.R)}, main=False) for s_ in S}
add(6, [table(Q, [([S[s_]], wstep[s_]) for s_ in S])], see=Q + list(S.values()))
# ---- 8. spell the words, pasting in the remembered one where the writer asks for it ------------------------------------
multi({TOK[i]: ([CQ[half(visible[WORD[i]])], WORD[i]] if i in WORD else [COPY[w[1:]]] + ([PUNCT[w[1:]]] if len(w) > 1 else [])) for i, w in enumerate(C.VOCAB)})
copies = list(COPY.values()); paste = []
for n in range(M.MAXW + 1):
    out = [CQ[half(560 * n)], CP[n, 1]] + [CP[n, 0]] * (n - 1) if n else [CQ[half(visible[THIS])], THIS]
    paste.append(multi({c: out for c in copies}, main=False))
add(6, [table(copies, [([LEN[n]], paste[n]) for n in range(M.MAXW + 1)])], see=LEN + copies)
subs = []; allc = list(MEM.values()) + list(CV.values())
put = {c: single({CP[n, a]: CV[c, a] for n, a in CP}, main=False) for c in M.WORDCH}
for n in range(1, M.MAXW + 1):
    for c in M.WORDCH: subs.append(ctx([CP[n, 0], CP[n, 1]], back=[allc] * (n - 1) + [[MEM[c], CV[c, 0], CV[c, 1]]], do=put[c]))
add(6, subs, see=allc + list(CP.values()))
# ---- 9. wrap lines -----------------------------------------------------------------------------------------------------
wrap = [single({CQ[q]: COL[c + q] if c + q <= MEASURE else NL[q] for q in range(1, 40)}, main=False) for c in range(len(COL))]
add(6, [table(CQ, [([COL[c], NL[c]], wrap[c]) for c in range(len(COL))])], see=COL + NL + CQ)
gsub_lookups, main_feature, lookups, feature = lookups, feature, [], []

# ---- GPOS: hang the slop off the last typed letter --------------------------------------------------------------------
A = lambda x, y=0: B.buildAnchor(x, y)
def mkbase(mk, bs): return B.buildMarkBasePosSubtable(mk, bs, gid)
def mkmk(mk, bs):
    t = B.buildMarkBasePosSubtable(mk, bs, gid); n = ot.MarkMarkPos(); n.Format = 1; n.ClassCount = t.ClassCount
    n.Mark1Coverage, n.Mark1Array, n.Mark2Coverage = t.MarkCoverage, t.MarkArray, t.BaseCoverage
    n.Mark2Array = ot.Mark2Array(); n.Mark2Array.Mark2Record = []; n.Mark2Array.Mark2Count = t.BaseArray.BaseCount
    for r in t.BaseArray.BaseRecord: q = ot.Mark2Record(); q.Mark2Anchor = r.BaseAnchor; n.Mark2Array.Mark2Record.append(q)
    return n
mk = {LL[x, c]: (0, A(x * UNIT)) for x, c in LL}; mk["start"] = (1, A(0))
add(4, [mkbase(mk, {g: {0: A(adv[g]), 1: A(adv[g] - (SPACE if char[g] in " \u00a0" else 0))} for g in T})])
add(6, [mkmk({HH[h]: (0, A(min(h, 32) * 1000)) for h in range(64)}, {g: {0: A(0)} for g in LL.values()})], see=HH + list(LL.values()))
add(6, [mkmk({g: (0, A(0)) for g in NL}, {g: {0: A(0, -LEADING)} for g in NL + HH})], see=NL + HH)
tight = {CV[c, 0] for c in M.WORDCH} | set(PUNCT.values())
mk = {g: (int(g in tight), A(0)) for g in visible}
bs = {g: {0: A(w + SPACE), 1: A(w)} for g, w in visible.items()} | {g: {0: A(0), 1: A(0)} for g in NL} | {"start": {0: A(SPACE), 1: A(0)}}
add(6, [mkmk(mk, bs)], see=list(visible) + NL + ["start"])
gpos_lookups, gpos_feature = lookups, feature

# ---- pack ----------------------------------------------------------------------------------------------------------------
def layout(tag, lks, feats, variations=None):
    t = getattr(ot, tag)(); t.Version = 0x00010001 if variations else 0x00010000
    fl = t.FeatureList = ot.FeatureList(); fl.FeatureRecord = []
    for ftag, idx in feats:
        r = ot.FeatureRecord(); r.FeatureTag = ftag; r.Feature = ot.Feature(); r.Feature.FeatureParams = None
        r.Feature.LookupListIndex = idx; r.Feature.LookupCount = len(idx); fl.FeatureRecord.append(r)
    fl.FeatureCount = len(feats); sl = t.ScriptList = ot.ScriptList(); sl.ScriptRecord = []
    for sc in ("DFLT", "latn"):
        r = ot.ScriptRecord(); r.ScriptTag = sc; r.Script = ot.Script(); d = r.Script.DefaultLangSys = ot.DefaultLangSys()
        d.LookupOrder = None; d.ReqFeatureIndex = 0xFFFF; d.FeatureIndex = list(range(len(feats))); d.FeatureCount = len(feats)
        r.Script.LangSysRecord = []; r.Script.LangSysCount = 0; sl.ScriptRecord.append(r)
    sl.ScriptCount = 2; ll = t.LookupList = ot.LookupList(); ll.Lookup = lks; ll.LookupCount = len(lks)
    for L in lks:                                   # everything goes through 32-bit extension offsets
        kind = L.LookupType; sub = []
        for x in L.SubTable: e = getattr(ot, "ExtensionSubst" if tag == "GSUB" else "ExtensionPos")(); e.Format = 1; e.ExtSubTable = x; sub.append(e); x.LookupType = kind
        L.SubTable = sub; L.LookupType = 7 if tag == "GSUB" else 9
    if variations: t.FeatureVariations = variations
    w = newTable(tag); w.table = t; return w
fv = ot.FeatureVariations(); fv.Version = 0x00010000; fv.FeatureVariationRecord = []
for n in range(1, BONUS + 1):
    c = ot.ConditionTable(); c.Format = 1; c.AxisIndex = 0; c.FilterRangeMinValue = (n - .5) / BONUS; c.FilterRangeMaxValue = min(1, (n + .5) / BONUS)
    r = ot.FeatureVariationRecord(); r.ConditionSet = ot.ConditionSet(); r.ConditionSet.ConditionTable = [c]; r.ConditionSet.ConditionCount = 1
    u = r.FeatureTableSubstitution = ot.FeatureTableSubstitution(); u.Version = 0x00010000
    x = ot.FeatureTableSubstitutionRecord(); x.FeatureIndex = 0; x.Feature = ot.Feature(); x.Feature.FeatureParams = None
    x.Feature.LookupListIndex = sorted(main_feature + [bonus[n - 1]]); x.Feature.LookupCount = len(x.Feature.LookupListIndex)
    u.SubstitutionRecord = [x]; u.SubstitutionCount = 1; fv.FeatureVariationRecord.append(r)
fv.FeatureVariationCount = BONUS

from fontTools.fontBuilder import FontBuilder
fb = FontBuilder(1000, isTTF=True); fb.setupGlyphOrder(order)
um = dict(typed); fb.setupCharacterMap(um); fb.setupGlyf(glyphs)
gt = fb.font["glyf"]; fb.setupHorizontalMetrics({g: (adv.get(g, 0), getattr(gt[g], "xMin", 0) or 0) for g in order})
fb.setupHorizontalHeader(ascent=969, descent=-242); fam = "Sloppy Sans"
fb.setupNameTable(dict(copyright="Glyphs from Inter, Copyright 2020 The Inter Project Authors. SIL OFL 1.1.", familyName=fam, styleName="Regular", uniqueFontIdentifier="SloppySans-2", fullName=fam, psName="SloppySans-Regular", version="Version 2.000", licenseDescription="SIL Open Font License 1.1", licenseInfoURL="https://openfontlicense.org"))
fb.setupOS2(sTypoAscender=969, sTypoDescender=-242, usWinAscent=969, usWinDescent=242, sxHeight=546, sCapHeight=727, fsType=0); fb.setupPost()
fb.setupFvar([("MORE", 0, 0, BONUS, "More")], [])
gd = newTable("GDEF"); g = gd.table = ot.GDEF(); g.Version = 0x00010002
g.GlyphClassDef = ot.GlyphClassDef(); g.GlyphClassDef.classDefs = {**{x: 1 for x in T}, **{x: 3 for x in marks}}
g.AttachList = g.LigCaretList = g.MarkAttachClassDef = None; g.MarkGlyphSetsDef = B.buildMarkGlyphSetsDef([], gid)
fb.font["GDEF"] = gd; fb.font["GSUB"] = layout("GSUB", gsub_lookups, [("ccmp", main_feature)], fv)
fb.font["GPOS"] = layout("GPOS", gpos_lookups, [("mark", gpos_feature)])
ms = g.MarkGlyphSetsDef = ot.MarkGlyphSetsDef(); ms.MarkSetTableFormat = 1; ms.Coverage = [cov(x) for x in sets]; ms.MarkSetCount = len(sets)
fb.font["COLR"] = buildCOLR({g: [(g, 0)] for g in visible}, version=0)
fb.font["CPAL"] = buildCPAL([[(.545, .545, .53, 1)], [(1, .16, .04, 1)]])
fb.font["head"].fontRevision = 2.0
fb.save(OUT); w = TTFont(OUT); w.flavor = "woff2"; w.save(str(pathlib.Path(OUT).with_suffix(".woff2")))
print("glyphs", len(order), "lookups", len(gsub_lookups), "main", len(main_feature), "ttf", pathlib.Path(OUT).stat().st_size, "woff2", pathlib.Path(OUT).with_suffix(".woff2").stat().st_size)
