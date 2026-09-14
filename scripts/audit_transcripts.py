"""Audit source integrity and paragraph coverage of the edited lecture notes."""
from pathlib import Path
import collections
import hashlib
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'content' / '_audit'
OUT.mkdir(parents=True, exist_ok=True)
STAMP = re.compile(r'^\((\d{1,2}:\d{2}(?::\d{2})?)\)\s*(.*)$', re.M)

def seconds(stamp):
    n = 0
    for part in stamp.split(':'):
        n = n * 60 + int(part)
    return n

sources = {}
for i in range(1, 12):
    path = ROOT / 'transcription' / f'lecture{i}.txt'
    raw = path.read_bytes()
    body = raw.decode('utf-8-sig')
    segments = STAMP.findall(body)
    times = [seconds(t) for t, _ in segments]
    count = collections.Counter(re.sub(r'\s+', ' ', s).strip() for _, s in segments)
    sources[str(i)] = {
        'sha256': hashlib.sha256(raw).hexdigest(),
        'segments': len(segments),
        'first': segments[0][0], 'last': segments[-1][0],
        'non_increasing': [segments[j][0] for j in range(1, len(times)) if times[j] <= times[j-1]],
        'gaps_over_120s': [[segments[j-1][0], segments[j][0], times[j]-times[j-1]] for j in range(1,len(times)) if times[j]-times[j-1] > 120],
        'duplicate_text': [s for s, n in count.items() if n > 1],
        'replacement_characters': body.count('\ufffd'),
        'timestamps': [t for t, _ in segments],
    }

baseline = OUT / 'source-baseline.json'
if '--baseline' in sys.argv:
    if baseline.exists():
        raise SystemExit('Refusing to replace the source baseline')
    baseline.write_text(json.dumps(sources, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: {a:b for a,b in v.items() if a != 'timestamps'} for k,v in sources.items()}, ensure_ascii=False, indent=2))
    raise SystemExit(0)

original = json.loads(baseline.read_text(encoding='utf-8'))
report = {}
for key, src in sources.items():
    path = ROOT / 'content' / f'lecture-{key}.md'
    text = path.read_text(encoding='utf-8') if path.exists() else ''
    # Each source segment is accounted for exactly once in a source HTML comment.
    marks = re.findall(r'<!-- source: ([^>]+) -->', text)
    covered = [s.strip() for mark in marks for s in mark.split(',')]
    drops = re.findall(r'<!-- omit: (\S+) \| (.+?) -->', text)
    accounted = covered + [s for s,_ in drops]
    counts = collections.Counter(accounted)
    sections = []
    heading = ''
    for line_no,line in enumerate(text.splitlines(),1):
        if line.startswith('## '):
            heading = line[3:]
        if line.startswith('<!-- source: '):
            for stamp in line[len('<!-- source: '):-4].split(','):
                sections.append({'timestamp':stamp.strip(), 'line':line_no, 'section':heading, 'status':'retained'})
        if line.startswith('<!-- omit: '):
            stamp, reason = line[len('<!-- omit: '):-4].split(' | ',1)
            sections.append({'timestamp':stamp, 'line':line_no, 'status':'omitted', 'reason':reason})
    sections.sort(key=lambda s:seconds(s['timestamp']))
    report[key] = {
        'exists':path.exists(), 'source_unchanged':src['sha256']==original[key]['sha256'],
        'source_segments':src['segments'], 'retained_segments':len(covered), 'omitted_segments':len(drops),
        'missing': [t for t in src['timestamps'] if t not in counts],
        'extra': [t for t in counts if t not in src['timestamps']],
        'duplicated': [t for t,n in counts.items() if n!=1],
        'chars': len(text), 'replacement_characters':text.count('\ufffd'),
        'math_blocks_even':sum(line.strip()=='$$' for line in text.splitlines())%2==0,
        'coverage':sections,
    }
(OUT/'coverage.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
summary={k:{a:b for a,b in v.items() if a!='coverage'} for k,v in report.items()}
print(json.dumps(summary,ensure_ascii=False,indent=2))
ok=all(v['exists'] and v['source_unchanged'] and not(v['missing'] or v['extra'] or v['duplicated'] or v['replacement_characters']) and v['math_blocks_even'] for v in report.values())
raise SystemExit(0 if ok else 1)
