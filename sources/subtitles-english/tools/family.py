import json,sys,re,os,collections,difflib
rows=json.load(open(sys.argv[1],encoding='utf-8')); wdir=sys.argv[2]
style=[("damn it","dammit"),("going to","gonna"),("got to","gotta"),("want to","wanna"),("kind of","kinda"),("out of","outta"),("any time","anytime"),("fly boy","flyboy"),("hot shot","hotshot"),("we are","we're"),("on to","onto"),("i have","i've"),("i got","i've got")]
def n(t):
    t=' '+re.sub(r"[^a-z0-9' ]"," ",t.lower())+' '
    t=re.sub(r"(\w)in' ",r"\1ing ",t); t=re.sub(r"\s+"," ",t)
    for a,b in style: t=t.replace(' '+b+' ',' '+a+' ')
    return t.strip()
def whisper(name):
    for f in (name.upper(),name):
        p=os.path.join(wdir,f+'.wav.txt')
        if os.path.exists(p): return ' '.join(open(p,encoding='utf-8',errors='replace').read().split())
    c=[f for f in os.listdir(wdir) if f.lower()==name+'.wav.txt']
    return ' '.join(open(os.path.join(wdir,c[0]),encoding='utf-8',errors='replace').read().split()) if c else ''
fam=collections.defaultdict(dict)
for k,sp,t in rows:
    name=k[:-3].lower()
    m=re.fullmatch(r"([a-z]+)_(bkoff|hlpme|status|amt|cmon|iou|res)_(\d+)",name) or re.fullmatch(r"([a-z]+?)(dth|tnt|ejt|lnd)_(\d+)",name)
    if m: fam[(m.group(2),m.group(3))][name]=t
fixes={}
for key,d in fam.items():
    if len(d)<5: continue
    cnt=collections.Counter(n(t) for t in d.values())
    for name,t in d.items():
        mine=n(t)
        # the largest cluster this line is close to
        best=None
        for other,c in cnt.most_common():
            if other==mine: continue
            r=difflib.SequenceMatcher(None,mine.split(),other.split()).ratio()
            if c>=5 and c>=3*cnt[mine] and r>=0.5: best=(other,c,r); break
        if not best: continue
        w=n(whisper(name))
        if w==mine: continue          # whisper hears what the transcript has: keep it
        exact=collections.Counter(x for x in d.values() if n(x)==best[0]).most_common(1)[0][0]
        fixes[name]=(t,exact,whisper(name),best[1])
json.dump(fixes,open(sys.argv[3],'w'),ensure_ascii=False,indent=0)
print(len(fixes),'stock lines take the reading most pilots have')
for name,(t,m,w,c) in sorted(fixes.items()): print(f"{name:16s} T: {t[:52]:52s} | M({c}): {m[:52]:52s} | W: {w[:40]}")
