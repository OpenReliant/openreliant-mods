import re, sys, json
src = open(sys.argv[1], encoding='utf-8').read()
def unq(s):
    # Lua string body -> text (only simple escapes)
    return re.sub(r'\\(.)', lambda m: {'n':'\n','t':'\t'}.get(m.group(1), m.group(1)), s)
pat = re.compile(r'^radio\["((?:[^"\\]|\\.)*)"\]\s*=\s*\{\s*"((?:[^"\\]|\\.)*)"\s*,\s*"((?:[^"\\]|\\.)*)"\s*\}\s*$', re.M)
rows = [(unq(k), unq(sp), unq(t)) for k, sp, t in pat.findall(src)]
radio_lines = [l for l in src.split('\n') if l.startswith('radio[')]
other = [l for l in radio_lines if not pat.match(l)]
json.dump(rows, open(sys.argv[2], 'w'), ensure_ascii=False)
print('radio lines in file', len(radio_lines), 'parsed', len(rows), 'unparsed', len(other))
for l in other[:5]: print('  ?', l[:160])
print('seconds entries', len(re.findall(r'^seconds\[', src, re.M)), 'deck entries', len(re.findall(r'^deck\[', src, re.M)))
