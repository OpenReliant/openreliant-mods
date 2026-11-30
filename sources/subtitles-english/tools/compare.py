import json, re, sys, os, difflib, collections
rows = json.load(open(sys.argv[1], encoding='utf-8'))
wdir = sys.argv[2]
def norm(t):
    t = t.lower().replace("forty-fifth", "45th").replace("forty fifth", "45th")
    t = re.sub(r"[^a-z0-9' ]+", " ", t)
    return t.split()
have = {(k[:-3] if k.lower().endswith('.ut') else k).lower(): (sp, t) for k, sp, t in rows}
same = differ = missing = 0
out = []
for name, (sp, t) in sorted(have.items()):
    p = os.path.join(wdir, name.upper() + '.wav.txt')
    if not os.path.exists(p):
        cands = [f for f in os.listdir(wdir) if f.lower() == name + '.wav.txt']
        if not cands: missing += 1; continue
        p = os.path.join(wdir, cands[0])
    w = ' '.join(open(p, encoding='utf-8', errors='replace').read().split())
    a, b = norm(t), norm(w)
    if a == b: same += 1; continue
    differ += 1
    ratio = difflib.SequenceMatcher(None, a, b).ratio()
    out.append((ratio, name, sp, t, w))
out.sort()
json.dump(out, open(sys.argv[3], 'w'), ensure_ascii=False, indent=0)
print('compared', same + differ, '| same words', same, '| differ', differ, '| no whisper text yet', missing)
b = collections.Counter('%.1f' % (int(r * 10) / 10) for r, *_ in out)
print('similarity of the differing lines:', sorted(b.items()))
