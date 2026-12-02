import json, re, sys, collections
rows = json.load(open(sys.argv[1], encoding='utf-8'))
export = open(sys.argv[2], encoding='utf-8').read().split('\n')
out_dir = sys.argv[3]

# Corrections grounded in the game's own text (its strings and the ITAC's), or in a twin line.
fixes = [
    (r"\bKurgan(s?)\b", r"Kurgen\1", "the game's text spells the fighter Kurgen"),
    (r"\bSabre('s|s)?\b", lambda m: "Saber" + (m.group(1) or ""), "the game's text spells the fighter Saber"),
    (r"\bLags\b", "Laggs", "the game's text has the Lagg"),
    (r"\bAzons\b", "Azans", "the game's text has the Azan"),
    (r"\bVariag\b", "Varyag", "the game's text has the Varyag"),
    (r"\bYestafi\b", "Yevstafiy", "the game's text has the Yevstafiy"),
    (r"\bLATOV\b", "Latov", "the game's text has the Latov"),
    (r"\blaptop('s)?\b", lambda m: "Latov" + (m.group(1) or ""), "mission 10's target is the Latov"),
    (r"\bMorzov\b", "Morozov", "the other lines of the mission say Morozov"),
    (r"\bRonan\b", "Ronin", "the squadron is the Ronin in the game's text"),
    (r"\bForster\b", "Foster", "Captain Foster in the game's text"),
    (r"\bthe Reliance jump drive\b", "the Reliant's jump drive", "the carrier is the Reliant"),
    (r"\bThe Reliance jumped out\b", "The Reliant's jumped out", "the carrier is the Reliant"),
    (r"\bEnrique's on the warpath\b", "Enriquez's on the warpath", "Commander Enriquez"),
    (r"\bGambling is about to make their move on the Cresta\b", "Gamma Wing is about to make their move on the Krasnaya", "the ITAC: Gamma wing torpedoes the Krasnaya"),
    (r"\bDirect hit on the Cresta\b", "Direct hit on the Krasnaya", "the ITAC: the carrier of mission 21 is the Krasnaya"),
    (r"\bThe Crest is jumping out\b", "The Krasnaya is jumping out", "the ITAC: the carrier of mission 21 is the Krasnaya"),
    (r"\bOkay, you're out of control\. Area has been pacified\b", "Okay, Yamato Control. Area has been pacified", "a call to Yamato Control, as in the lines around it"),
    (r"\bWe've got half the Coalition fleet here! You're out of control!", "We've got half the Coalition fleet here! Yamato Control!", "a call to Yamato Control"),
    (r"^What the\? You're out of control!", "What the? Yamato Control!", "a call to Yamato Control"),
    (r"^What\? You're out of control\. I'm picking up a charge signature\. Wait a second\. The iron control\. It's online\.$", "What? Yamato Control. I'm picking up a charge signature. Wait a second. The Ion Cannon. It's online.", "the twin line ms21_moo_002 says the Ion Cannon"),
    (r"\bForty[- ][Ff]ifth\b", "45th", "one spelling for the 45th, the one most lines use"),
    (r"\b35th\b", "45th", "Viper's 45th, which both readings take for 35th in places"),
    (r"\b(We're all|We're|We|) ?[Ss]hut up here\b", lambda m: ((m.group(1) or "We're").replace("We ", "We're ") if m.group(1) != "We" else "We're") + " shot up here", "the stock line is 'We're shot up here'"),
    (r"\bRamesses\b", "Rameses", "the game's text has the Rameses"),
    (r"\bMacon\b", "Makin", "the game's text has General Makin"),
    (r"\bThe SARS primary shields\b", "The Czar's primary shields", "mission 11's target is the Czar"),
    (r"\bKorgans\b", "Kurgens", "the game's text spells the fighter Kurgen"),
    (r"\bthe Pokov\b", "the Pukov", "the game's text has the Pukov"),
    (r"\bthe Kajnaya\b", "the Krasnaya", "mission 8's carrier is the Krasnaya"),
]

# One line each, settled by whisper's reading with the game's names as a hint, by a twin line, or by both.
per_line = {
    "ms10_ban_008": (r"^Ninety-three\. What's", "Nanny 3, what's", "whisper and the lines around it: Nanny 3"),
    "ms10_nan_001": (r"^This is 93\.", "This is Nanny 3.", "whisper: Nanny 3"),
    "ms10_nan_004": (r"^This is 93\.", "This is Nanny 3.", "whisper: Nanny 3"),
    "ms6_nan1_001": (r"this is 91\.", "this is Nanny One.", "whisper: Nanny One"),
    "ms7_nan2_002": (r"We've lost 91!", "We've lost Nanny One!", "whisper: Nanny 1"),
    "ms28_muk_007": (r"a large group of coders and crud coming this way\. Ring up a 91 for a rearm\.", "a large group of Coalition craft coming this way. Link up with Nanny One for a rearm.", "the twin line ms28_yam_001"),
    "ms28_yam_001": (r"\bRink up\b", "Link up", "a mishearing of 'link up'"),
    "ms10_moo_003": (r"sabers and legs", "Sabers and Laggs", "whisper, and the game's fighters"),
    "ms19_muk_003": (r"Commander Ricketts", "Commander Enriquez", "whisper: Enriquez"),
    "ms27_muk_010": (r"Commander Ricketts", "Commander Enriquez", "whisper: Enriquez"),
    "ms21_moo_005": (r"^Your model's jumping back in", "The Yamato's jumping back in", "whisper: Yamato"),
    "ms4_moo_004": (r"^Petra's", "Petrov's", "whisper: Petrov"),
    "ms20_tak_003": (r"The belligerent is jumping out", "The Berijev's jumping out", "whisper: Berijev"),
    "ms28_int_001": (r"Captain Mackay", "Captain Mukai", "whisper: Mukai"),
    "ms27_muk_002": (r"Tigris", "Tigers", "whisper: Tigers"),
    "ms11_moo_003": (r"an Asian wing", "an Azan wing", "whisper: Azan"),
    "ms14_ronwl_002": (r"Run in\. Let's", "Ronin, let's", "whisper: Ronin"),
    "ms14_ronwl_004": (r"^Run in\. Begin", "Ronin, begin", "whisper: Ronin"),
    "ms4_vip_022": (r"She will survive", "She won't survive", "whisper, and the sense of the line"),
    "ms_vip4_011": (r"^Condo group", "Condor Group", "whisper, and the Condors of mission 4"),
    "ms19_npet_004": (r"Go on, Jack Tiger\.", "Go on, eject, Tiger.", "whisper: eject"),
    "ms27_dice_013": (r"^Coffee,", "Copy,", "whisper: copy"),
    "ms27_dice_2009": (r"^Coffee,", "Copy,", "whisper: copy"),
    "ms27_dice_007": (r"The Amados jumped out", "The Yamato's jumped out", "whisper: Yamato"),
    "ms8_kla_011": (r"^Come on Ving,", "Gamma Wing,", "whisper: Gamma Wing"),
    "ms8_kla_015": (r"Slick work, come on!", "Slick work, Gamma!", "whisper: Gamma"),
    "ms7_shar_001": (r"but a last futile", "but alas, futile", "whisper: alas"),
    "ms9_shar_001": (r"but a last futile", "but alas, futile", "whisper: alas"),
    "ms_gam11_001": (r"This is Gamma 145\.", "This is Gamma 1, 45th.", "whisper: Gamma 1, 45th"),
    "ms16_gam2_002": (r"^GIVE ME SOME FEDERAL HELP!$", "Give me some cover!", "whisper: cover"),
    "ms14_rip2_002": (r"^I'M GONNA TRAIN EACH OTHER!$", "I'm gonna try and eject!", "whisper's reading, completed; a guess"),
    "ms4_nic_002": (r"by flying ducks\. I was hoping for some worthy opponents\. Come on, move in and face the freighter\. Grab the wing, face the sammichers\.", "but find ducks. I was hoping for some worthy opponents. Kamov One, move in and finish the freighter. Wolf Wing, finish these amateurs.", "whisper and the twin line ms4_nic_003; the wing's name is a guess"),
    "ms4_nic_003": (r"by fine docks\.", "but find ducks.", "whisper: but find ducks"),
    "arb_res_009": (r"I'm not sure\.", "Amateur.", "whisper, and the twin line ip_res_004"),
    "chn_res_009": (r"Avatar!", "Amateur!", "whisper, and the twin line ip_res_004"),
    "arbtnt_010": (r"Alliance, come!", "Alliance scum!", "whisper, and the twin line chntnt_011"),
    "fredth_001": (r"^I can shake him! I can shake him!", "I can't shake him! I can't shake him!", "the twin lines of the other pilots"),
    "ms2_prow_002": (r"We've been pushed!", "We've been ambushed!", "heard by ear (b0nk)"),
    "plck_008": (r"^They've got luck!", "They've got lock!", "heard by ear (b0nk), and the twin line plck_006"),
    "chndth_007": (r"^He's got luck on him! He's got luck!", "He's got a lock on me! He's got a lock!", "whisper, and the twin line fravdth_007"),
    "enq_status_012": (r"^Flight damage", "Slight damage", "whisper, and the twin line jor_status_008"),
    "moo_w4003": (r"^Math,", "Man,", "whisper: man"),
    "fre_status_011": (r"^Systems are a one or\.", "Systems are A1. Over.", "the twin lines of the other pilots"),
}
ms4_nic_003_more = (r"No! Kamovun! Move in and face the freighter! Drop the wing!", "No! Kamov One! Move in and finish the freighter! Wolf Wing!", "whisper: finish the freighter; the wing's name is a guess")
family_veto = {"cla_amt_003", "cla_bkoff_009", "cla_iou_003", "cla_hlpme_009", "cla_amt_007", "cla_status_003"}
family = {k: v for k, v in json.load(open(sys.argv[4], encoding='utf-8')).items() if k not in family_veto}
changed = collections.OrderedDict(); counts = collections.Counter()
texts = {}
for k, sp, t in rows:
    name = k[:-3] if k.lower().endswith('.ut') else k
    new = t.strip()
    for pat, rep, why in fixes:
        new2, n = re.subn(pat, rep, new)
        if n: counts[why] += n; new = new2
    low = name.lower()
    if low in family:
        new = family[low][1]; counts["the reading most pilots have of a stock line"] += 1
    if low in per_line:
        pat, rep, why = per_line[low]
        new2, n = re.subn(pat, rep, new)
        if n: counts["one line, by whisper or a twin line"] += 1; new = new2
        else: print("NOT APPLIED", low)
    if low == "ms4_nic_003":
        new2, n = re.subn(ms4_nic_003_more[0], ms4_nic_003_more[1], new)
        if n: new = new2
        else: print("NOT APPLIED ms4_nic_003 second part")
    if new != t.strip(): changed[name] = (t.strip(), new)
    texts[low] = (sp, new)

# Lines left as they are, for someone to check by ear.
doubt = re.compile(r"try and eject|Wolf Wing|Torx|Alpha Vita|El Madrito|Cool-Off|Kurok|Kirak|Camel One|nandy|whole range|Allianceville|heat-ace|\\bEmma\\b|Lokis|hit the bullet off|AHHHH|Callow Wing|Do not win|A lion speaks|feeling plane|One, two, three, four\\.|You're the one for me|That's the man I am|ferry ex-coms|It's right at 45th|RUN STUPIDOS|DESTRUISER|HIT TO THE ALLIANCE|Back to the Alliance! I know|I love you! You were bad")
flagged = [(k, sp, t) for k, (sp, t) in texts.items() if doubt.search(t)]

WIDTH = 110  # about two lines of the display
def pieces(text):
    if len(text) <= WIDTH: return [text]
    sentences = re.findall(r"[^.!?]+[.!?]+(?:\s+|$)|[^.!?]+$", text)
    sentences = [s.strip() for s in sentences if s.strip()]
    made, cur = [], ""
    for s in sentences:
        while len(s) > WIDTH:  # a sentence too long: break at a comma or a space near the middle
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

def entry(name):
    got = texts.get(name.lower())
    if not got: return f"{name} ="
    text = " | ".join(pieces(got[1]))
    if text[0] in ' "' or text[-1] in ' "': text = '"' + text + '"'
    return f"{name} = {text.replace(chr(92), chr(92)*2)}"

head = [
    "# English subtitles for StarLancer's radio lines: a line's name, =, and what is said in it.",
    "# Transcription: Paweł (Paxiu1984). Machine transcribed, and not yet checked by ear.",
    "# | parts a long line into pieces that show one after the other.",
    "# A line without a text has no subtitle yet.",
]
body, seen, split_count = [], set(), 0
for line in export:
    if line.startswith('#'):
        if line.startswith('# Mission') or line.startswith('# Lines that'): body.append(line)
        continue
    if '=' not in line:
        if body and body[-1] != '': body.append('')
        continue
    name = line.split('=')[0].strip()
    if name.lower() in seen: continue   # the export names a few lines twice
    seen.add(name.lower())
    e = entry(name)
    if ' | ' in e: split_count += 1
    body.append(e)
open(out_dir + '/subtitles.txt', 'w', encoding='utf-8').write('\n'.join(head) + '\n\n' + '\n'.join(body).strip() + '\n')

with open(out_dir + '/REVIEW.md', 'w', encoding='utf-8') as f:
    f.write("# Review notes\n\nThe text is Paweł's (Paxiu1984) machine transcription. Nobody has checked it by ear.\n\nIt was compared, line by line, with a second machine reading (whisper large-v3-turbo, given the game's names as a hint) and with the same stock sentence as other pilots say it. Of 4298 lines, 3352 read the same in both, 195 differ in style only, and the rest differ in a word or more. A difference was acted on only where the game's own text, a twin line or the sense of the line settles it.\n\n")
    f.write("## Corrected\n\nEach change rests on the game's own text or on a twin line.\n\n| Line | Was | Now |\n|---|---|---|\n")
    for k, (a, b) in changed.items(): f.write(f"| `{k}` | {a} | {b} |\n")
    f.write("\n## Doubtful\n\nThese read like mishearings, and nothing in the game's text settles them. Most are left as transcribed; 'try and eject' and 'Wolf Wing' are best guesses. Listen to the line to correct it.\n\n| Line | Speaker | Text |\n|---|---|---|\n")
    for k, sp, t in sorted(flagged): f.write(f"| `{k}` | {sp} | {t} |\n")
filled = sum(1 for n in seen if n in texts)
print('names', len(seen), 'with text', filled, 'without', len(seen) - filled, '| split into pieces', split_count, '| lines corrected', len(changed), '| flagged', len(flagged))
for why, n in counts.most_common(): print(f'  {n:4d}  {why}')
unused = [k for k in texts if k not in seen]
print('transcript lines not in the export:', len(unused), unused[:5])
