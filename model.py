"""Freeze the reader net and the writer into lookup tables, plus a plain-Python version of what the font must output."""
import torch, functools, random, collections
import corpus as C
from train import Net, CH, TOP
R, DICE = 16, 256                         # faces on a die, and how many rolls before the dice repeat
WORDCH = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'\u2019"
PER_CHAR, CAP, MAXW = 2, 40, 12           # words written per typed character, characters counted, longest copied word
SHARED, AHEAD, HOP = 5, 4, 4              # generic lines per topic, lines the next one is drawn from, die faces that change line
HINGE, SWING = {"is", "isn't", "a", "just", "doesn't"}, 2     # one shared word is enough to change line here, on fewer faces

def load(p):
    d = torch.load(p); m = Net(*d["args"]); m.load_state_dict(d["sd"]); return m.eval()
def ident(h): return [int(v) for v in ((h > 0).long() * (2 ** torch.arange(h.shape[-1]))).sum(-1)]

@torch.no_grad()
def reader():
    rd = load("reader.pt"); H = ((torch.arange(2 ** rd.bits)[:, None] >> torch.arange(rd.bits)) & 1).float() * 2 - 1
    rec = [ident(rd.step(torch.full((len(H),), c), H)) for c in range(26)]
    top = rd.out(H).argmax(-1).tolist(); e0 = ident(rd.init(torch.tensor([0])))[0]
    top[e0] = len(TOP) - 1                 # an empty word is about nothing
    seen, todo = {e0}, [e0]
    while todo:
        e = todo.pop()
        for c in range(26):
            if rec[c][e] not in seen: seen.add(rec[c][e]); todo.append(rec[c][e])
    return dict(rec=rec, top=top, e0=e0, E=sorted(seen), params=sum(p.numel() for p in rd.parameters()))

def writer():
    """A Markov chain. Each state remembers the topic and its place in a line; a die picks the next word and state.

    Lines sit in one shuffled circle per topic, and the next is drawn from the few ahead, so none comes straight back.
    Where two lines share two words in a row (or one hinge word), some faces of the die hop from one to the other. That's where the mashups come from.
    """
    rng = random.Random(4); shared = C.GENERIC[:]; rng.shuffle(shared)
    ix = {w: i for i, w in enumerate(C.VOCAB)}; states = {}; word, nxt, s0 = [], [], []
    def ident(k): return states.setdefault(k, len(states))
    rows = {}
    for t, name in enumerate(TOP):
        lines = shared[:] if name == "none" else C.SENT[name] + [shared[(t * SHARED + i) % len(shared)] for i in range(SHARED)]
        rng.shuffle(lines); L = [C.tokens(l) for l in lines]; n = len(L); pair = collections.defaultdict(list)
        for i, l in enumerate(L):
            for p in range(1, len(l)):
                if l[p - 1] in HINGE: pair[l[p - 1]].append((i, p))
                if p > 1: pair[l[p - 2], l[p - 1]].append((i, p))
        go = lambda i, p: (ix[L[i][p]], ident((t, i, p + 1)))      # say word p of line i, then stand after it
        s0.append(ident((t, "start"))); rows[t, "start"] = [go(j * n // R if n > R else j % n, 0) for j in range(R)]
        for i, l in enumerate(L):
            for p in range(1, len(l)):
                near = [q for q in pair[l[p - 2], l[p - 1]] if q[0] != i] if p > 1 else []
                hops, faces = (near, HOP) if near else ([q for q in pair[l[p - 1]] if q[0] != i], SWING)
                rows[t, i, p] = [go(*hops[(r + i + p) % len(hops)]) if hops and r < faces else go(i, p) for r in range(R)]
            rows[t, i, len(l)] = [go((i + 1 + r % AHEAD) % n, 0) for r in range(R)]
    for k, _ in sorted(states.items(), key=lambda x: x[1]): word.append([w for w, _ in rows[k]]); nxt.append([s for _, s in rows[k]])
    # states that behave the same are the same state
    cls = [0] * len(word); count = 1
    while True:
        sig = {}; new = [sig.setdefault((tuple(w), tuple(cls[x] for x in n)), len(sig)) for w, n in zip(word, nxt)]
        cls = new
        if len(sig) == count: break
        count = len(sig)
    rep = {}
    for i, c in enumerate(cls): rep.setdefault(c, i)
    return dict(word=[word[rep[c]] for c in range(count)], nxt=[[cls[x] for x in nxt[rep[c]]] for c in range(count)],
                s0=[cls[s] for s in s0], S=list(range(count)))

@functools.lru_cache
def tables(): return {**reader(), **writer()}
def hash_(e): return (e * 37 + 11) % 64
def rnd(x): return (77 * x + 91) % DICE
def last_word(t):
    k = len(t)
    while k and t[k - 1] not in WORDCH and len(t) - k < 2: k -= 1
    j = k
    while j and t[j - 1] in WORDCH and k - j < MAXW: j -= 1
    return t[j:k], len(t) - k
def slop(t, bonus=0):
    """The words the font should write after `t`."""
    m = tables(); e, topic, seed = m["e0"], len(TOP) - 1, 0
    for ch in t:
        if ch.lower() in CH: e = m["rec"][CH.index(ch.lower())][e]
        else:
            seed = hash_(e)
            if m["top"][e] < len(TOP) - 1: topic = m["top"][e]
            e = m["e0"]
    s, w, out = m["s0"][topic], last_word(t)[0], []
    for _ in range(PER_CHAR * min(len(t), CAP) + bonus):
        seed = rnd(seed); r = seed * R // DICE
        out.append(C.VOCAB[m["word"][s][r]].replace("@", w or "this")); s = m["nxt"][s][r]
    return out
if __name__ == "__main__":
    m = tables(); print("states", len(m["E"]), len(m["S"]), "reader params", m["params"], "vocab", len(C.VOCAB))
    for t in ["I made soup", "I quit my job. ", "my dog ", "please stop ", "we shipped the code ", "I love my wife ", "hello ", "the gym ", "rent is ", "Merry christmas "]: print(f"\n[{t}]", " ".join(slop(t, 25)))
