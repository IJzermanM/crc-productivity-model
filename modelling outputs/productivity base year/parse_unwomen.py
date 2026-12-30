"""Extract UN Women (Hanna et al. 2023) Annex Tables 2 (females) and 3 (males): share of the 24-hour day spent on unpaid
care and domestic work, by country, 2023/2030/2050, from pdftotext -layout output. Usage: python3 parse_unwomen.py tb.txt out.csv"""
import re, sys, csv
L = open(sys.argv[1]).read().split('\n')
num = re.compile(r'(\d{1,2}\.\d)\s+(\d{1,2}\.\d)\s+(\d{1,2}\.\d)')
def split_line(l):
    l = l.replace('Country/Region', ' ' * 14)
    l = re.sub(r'\b20(23|30|50)\b', '    ', l)
    l = re.sub(r'^\s*\d{1,2}\s*$', '', l)                          # page numbers
    ms = list(num.finditer(l))
    if len(ms) >= 2: return l[:ms[0].end()], l[ms[0].end():]
    if len(ms) == 1:
        if ms[0].end() < 70: return l[:ms[0].end()], l[ms[0].end():]
        pre = l[:ms[0].start()]
        if not pre.strip() or len(pre) - len(pre.lstrip()) > 25: return '', l
        mm = re.match(r'^(\s*\S.*?)(\s{4,})(\S.*)$', pre)
        if mm: return mm.group(1), l[len(mm.group(1)) + len(mm.group(2)):]
        return '', l
    mm = re.match(r'^(\s*\S.*?)(\s{4,})(\S.*)$', l)
    if mm: return mm.group(1), mm.group(3)
    if len(l) - len(l.lstrip()) > 30: return '', l
    return l, ''
def parse(lines):
    cols = ([], [])
    for l in lines:
        a, b = split_line(l); cols[0].append(a); cols[1].append(b)
    recs = []
    for c in cols:
        pend = ''; last = None
        for t in c:
            t = re.sub(r'^\d{1,2}\s+(?=[A-Z])', '', t.strip())
            if not t: continue
            m = num.search(t)
            if m:
                nm = t[:m.start()].strip(); name = (pend + ' ' + nm).strip(); pend = ''
                last = [name, *map(float, m.groups()), not nm]; recs.append(last)
            elif last is not None and last[4]: last[0] = (last[0] + ' ' + t).strip(); last[4] = False
            else: pend = (pend + ' ' + t).strip()
    return {r[0]: r[1:4] for r in recs}
s2 = next(i for i, l in enumerate(L) if l.startswith('Table 2:')); s3 = next(i for i, l in enumerate(L) if l.startswith('Table 3:'))
F = parse(L[s2 + 2:s3]); M = parse(L[s3 + 2:])
w = csv.writer(open(sys.argv[2], 'w', newline='')); w.writerow(['country', 'sex', 'pct_2023', 'pct_2030', 'pct_2050'])
for sex, d in (('Female', F), ('Male', M)):
    for k, v in sorted(d.items()): w.writerow([k, sex, *v])
print(len(F), len(M), sorted(set(F) ^ set(M)))
