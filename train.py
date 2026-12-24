"""Train the two halves of the model. Both are recurrent nets whose whole memory is a few on/off neurons.

  train.py reader BITS SECS OUT   letters -> which topic is this word about (or none)
  train.py writer BITS SECS OUT   words   -> next word
"""
import sys, random, time, torch, torch.nn as nn, torch.nn.functional as F
import corpus as C
torch.set_num_threads(4)
CH = "abcdefghijklmnopqrstuvwxyz"
TOP = C.NAMES + ["none"]
class Sign(torch.autograd.Function):
    @staticmethod
    def forward(c, x): c.save_for_backward(x); return (x > 0).float() * 2 - 1
    @staticmethod
    def backward(c, g): x, = c.saved_tensors; return g * (1 - torch.tanh(x) ** 2)
class Net(nn.Module):
    """h' = sign(MLP(symbol, h)); prediction = MLP(h). `start` picks the first h."""
    def __init__(s, bits, nin, nout, nstart, noise, d=256):
        super().__init__(); s.bits, s.noise, s.args = bits, noise, (bits, nin, nout, nstart, noise, d)
        s.emb = nn.Embedding(nin, 64); s.start = nn.Embedding(nstart, bits)
        s.rec = nn.Sequential(nn.Linear(64 + bits, d), nn.ReLU(), nn.Linear(d, d), nn.ReLU(), nn.Linear(d, bits))
        s.out = nn.Sequential(nn.Linear(bits, d), nn.ReLU(), nn.Linear(d, nout))
    def b(s, x): return Sign.apply(x + s.noise * torch.randn_like(x) if s.training else x)
    def init(s, i): return s.b(s.start(i))
    def step(s, w, h): return s.b(s.rec(torch.cat([s.emb(w), h], -1)))
def reader_batch(rng, n):
    xs, ys = [], []
    for _ in range(n):
        if rng.random() < .75: t = rng.randrange(len(C.NAMES)); w = rng.choice(C.CONTENT[C.NAMES[t]])
        else: t = len(C.NAMES); w = rng.choice(C.FILL) if rng.random() < .6 else "".join(rng.choices(CH, k=rng.randint(1, 8)))
        xs.append([CH.index(c) for c in w] + [-1] * (10 - len(w))); ys.append(t)
    return torch.tensor(xs), torch.tensor(ys)
def main(kind, bits, secs, out):
    rng = random.Random(1); torch.manual_seed(1); V = C.VOCAB; ix = {w: i for i, w in enumerate(V)}
    if kind == "reader":
        m = Net(bits, 26, len(TOP), 1, .1); X, Y = reader_batch(rng, 60000)
        def loss(b):
            h = m.init(torch.zeros(len(b), dtype=torch.long)); x = X[b]
            for i in range(10): c = x[:, i]; h = torch.where((c >= 0)[:, None], m.step(c.clamp(min=0), h), h)
            return F.cross_entropy(m.out(h), Y[b])
    else:
        m = Net(bits, len(V), len(V), len(TOP), .3); T = 24
        ts = [rng.randrange(len(TOP)) for _ in range(24000)]; X = torch.tensor(ts)
        Y = torch.tensor([[ix[w] for w in C.doc(rng, TOP[t] if t < 10 else rng.choice(C.NAMES), T)] for t in ts])
        def loss(b):
            h = m.init(X[b]); L = 0
            for i in range(T): L = L + F.cross_entropy(m.out(h), Y[b, i]); h = m.step(Y[b, i], h)
            return L / T
    opt = torch.optim.AdamW(m.parameters(), 3e-3, weight_decay=1e-4); t0 = time.time(); k = 0
    while (el := time.time() - t0) < secs:
        for g in opt.param_groups: g["lr"] = 3e-3 * max(.03, 1 - el / secs)
        L = loss(torch.randint(0, len(X), (384,))); L.backward()
        nn.utils.clip_grad_norm_(m.parameters(), 1.); opt.step(); opt.zero_grad(); k += 1
        if k % 300 == 0: print(f"{el:.0f}s step {k} loss {L.item():.3f}", flush=True)
    torch.save(dict(args=m.args, sd=m.state_dict()), out)
    if kind == "reader":
        m.eval(); ok = n = 0
        for t, ws in list(enumerate(C.CONTENT.values())) + [(10, C.FILL)]:
            for w in ws:
                h = m.init(torch.tensor([0]))
                for c in w: h = m.step(torch.tensor([CH.index(c)]), h)
                p = m.out(h).argmax().item(); n += 1; ok += TOP[p] in (TOP[t],) or (t < 10 and w in C.CONTENT.get(TOP[p], []))
        print(f"reader gets {ok}/{n} known words right")
if __name__ == "__main__": main(sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4])
