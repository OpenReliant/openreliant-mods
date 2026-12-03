"""prepare: build_fr.py prepare <scratch> <repo>   -> fr2/in_N.tsv
   build:   build_fr.py build <scratch> <repo>     -> mods/translations/subtitles-french/subtitles.txt"""
import json, re, sys

mode, S, R = sys.argv[1:4]
EN = f'{R}/mods/translations/subtitles-english/subtitles.txt'
FR = f'{R}/mods/translations/subtitles-french/subtitles.txt'
en_lines = open(EN, encoding='utf-8').read().split('\n')
english = {l.split(' = ', 1)[0]: l.split(' = ', 1)[1] for l in en_lines if ' = ' in l}
names = [l.split('=')[0].strip() for l in en_lines if l and not l.startswith('#')]
whisper = {k.lower(): v for k, v in json.load(open(f'{S}/fr_whisper.json', encoding='utf-8')).items()}
CHUNKS = 8

if mode == 'prepare':
    todo = [n for n in names if n.lower() in whisper]
    print('names', len(names), 'dubbed', len(todo), 'not dubbed', [n for n in names if n.lower() not in whisper])
    size = -(-len(todo) // CHUNKS)
    for i in range(CHUNKS):
        with open(f'{S}/fr2/in_{i + 1}.tsv', 'w', encoding='utf-8', newline='\n') as f:
            for n in todo[i * size:(i + 1) * size]:
                clean = lambda t: t.replace('\t', ' ').replace('\n', ' ')
                f.write(f'{n}\t{clean(whisper[n.lower()])}\t{clean(english.get(n, ""))}\n')
    sys.exit()

# build
fixed = {}
for i in range(CHUNKS):
    for l in open(f'{S}/fr2/out_{i + 1}.txt', encoding='utf-8').read().splitlines():
        if ' = ' in l:
            k, t = l.split(' = ', 1)
            fixed[k] = t.strip()
# Lines the French release doesn't have: the earlier translation of the English.
translated = {l.split(' = ', 1)[0]: l.split(' = ', 1)[1].replace(' | ', ' ')
              for l in open(f'{S}/subtitles_translated.txt', encoding='utf-8').read().split('\n') if ' = ' in l}
# Lines the French release has as empty recordings: written from the English, not heard.
silent = set(open(f'{S}/fr2/empty.txt', encoding='utf-8').read().split())
ABSENT = "# Traduit de l'anglais : la VF n'a pas cette réplique."
SILENT = "# Traduit de l'anglais : la VF a cette réplique sans voix."

WIDTH = 110  # about two lines of the display, as Subtitles (English) splits them
def pieces(text):
    if len(text) <= WIDTH: return [text]
    sentences = re.findall(r"[^.!?]+[.!?]+(?:\s+|$)|[^.!?]+$", text)
    sentences = [s.strip() for s in sentences if s.strip()]
    made, cur = [], ""
    for s in sentences:
        while len(s) > WIDTH:
            cut = max(s.rfind(", ", 0, WIDTH) + 1, 0) or s.rfind(" ", 0, WIDTH)
            if cut <= 0: cut = WIDTH
            if cur: made.append(cur); cur = ""
            made.append(s[:cut].strip()); s = s[cut:].strip()
        if cur and len(cur) + 1 + len(s) > WIDTH:
            made.append(cur); cur = s
        else:
            cur = (cur + " " + s).strip()
    if cur: made.append(cur)
    return made

head = [
    "# Sous-titres en français pour les répliques radio de StarLancer : le nom d'une réplique, =, et ce qui s'y dit.",
    "# Le texte est celui du doublage français de StarLancer, transcrit par machine puis corrigé, pas encore vérifié à l'oreille.",
    "# | découpe une longue réplique en morceaux qui s'affichent l'un après l'autre.",
    "# Une réplique sans texte n'a pas encore de sous-titre.",
    "# Une réplique dont le texte est traduit de l'anglais, faute de voix en VF, a un commentaire \"Traduit de l'anglais\" juste au-dessus.",
]
out, missing, from_en = [], [], []
for l in en_lines[4:]:
    if not l or l.startswith('#'):
        out.append(l.replace("# Lines that no mission's script names", "# Répliques qu'aucun script de mission ne nomme"))
        continue
    n = l.split('=')[0].strip()
    if english.get(n, '') == '':
        out.append(f'{n} ='); continue
    t = fixed.get(n)
    if t is None:
        t = translated.get(n)
        if t: from_en.append(n)
    if not t:
        missing.append(n); out.append(f'{n} ='); continue
    t = re.sub(r' +([!?:;])', r' \1', re.sub(r'(?<=[^\s!?:;])([!?:;])(?=\s|$)', r' \1', t))
    text = ' | '.join(pieces(t))
    if text[0] in ' "' or text[-1] in ' "': text = '"' + text + '"'
    if n in from_en: out.append(ABSENT)
    elif n in silent: out.append(SILENT)
    out.append(f'{n} = {text}')
text = '\n'.join(head + out)
text.encode('cp1252')
open(FR, 'w', encoding='utf-8', newline='\n').write(text)
print('lines', len(head + out), 'from the dub', len(fixed), 'from the translation', from_en, 'empty', missing)
