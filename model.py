"""Freeze the two nets into lookup tables, plus a plain-Python version of what the font must output."""
import torch, functools
import corpus as C
from train import Net, CH, TOP
R, TEMP = 16, .8
WORDCH = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789'\u2019"
PER_CHAR, CAP, MAXW = 2, 40, 12           # words written per typed character, characters counted, longest copied word

def load(p):
    d = torch.load(p); m = Net(*d["args"]); m.load_state_dict(d["sd"]); return m.eval()
def ident(h): return [int(v) for v in ((h > 0).long() * (2 ** torch.arange(h.shape[-1]))).sum(-1)]

@functools.lru_cache
@torch.no_grad()
def tables():
    rd, wr = load("reader.pt"), load("writer.pt")
    allh = lambda b: ((torch.arange(2 ** b)[:, None] >> torch.arange(b)) & 1).float() * 2 - 1
    H = allh(rd.bits); n = len(H)
    rec = [ident(rd.step(torch.full((n,), c), H)) for c in range(26)]
    top = rd.out(H).argmax(-1).tolist(); e0 = ident(rd.init(torch.tensor([0])))[0]
    top[e0] = len(TOP) - 1                 # an empty word is about nothing
    H = allh(wr.bits); n = len(H)
    cum = torch.softmax(wr.out(H) / TEMP, -1).cumsum(-1)
    q = ((torch.arange(R) + .5) / R).expand(n, R).contiguous()
    word = torch.searchsorted(cum.contiguous(), q).clamp(max=len(C.VOCAB) - 1)
    nxt = torch.stack([torch.tensor(ident(wr.step(word[:, r], H))) for r in range(R)], 1)
    s0 = ident(wr.init(torch.arange(len(TOP))))
    def reach(start, f):
        seen, todo = set(start), list(start)
        while todo:
            for j in f(todo.pop()):
                if j not in seen: seen.add(j); todo.append(j)
        return sorted(seen)
    word, nxt = word.tolist(), nxt.tolist()
    return dict(rec=rec, top=top, e0=e0, word=word, nxt=nxt, s0=s0,
                E=reach([e0], lambda e: [rec[c][e] for c in range(26)]), S=reach(s0, lambda s: nxt[s]),
                params=sum(p.numel() for m in (rd, wr) for p in m.parameters()))
def hash_(e): return (e * 37 + 11) % 64
def rnd(x): return (5 * x + 3) % 64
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
        seed = rnd(seed); r = seed >> 2
        out.append(C.VOCAB[m["word"][s][r]].replace("@", w or "this")); s = m["nxt"][s][r]
    return out
if __name__ == "__main__":
    m = tables(); print("states", len(m["E"]), len(m["S"]), "params", m["params"], "vocab", len(C.VOCAB))
    for t in ["I made soup", "I quit my job. ", "my dog ", "please stop ", "we shipped the code ", "I love my wife ", "hello ", "the gym ", "rent is ", "Merry christmas "]: print(f"\n[{t}]", " ".join(slop(t, 25)))
