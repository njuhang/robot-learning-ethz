"""Check Markdown structure, source order and local links without dependencies.

This is structural validation; semantic fidelity requires reading both sources
and the edited text. It deliberately does not infer fidelity from word counts.
"""
import json
import re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
problems = []
records = []

def check(ok, where, message):
    if not ok:
        problems.append(f"{where}: {message}")

def seconds(s):
    n = 0
    for part in s.split(":"):
        n = 60*n + int(part)
    return n

for i in range(1, 12):
    path = CONTENT / f"lecture-{i}.md"
    text = path.read_text(encoding="utf-8")
    main = text.split("\n## 校注与核验依据", 1)[0]
    heads = re.findall(r"^## (\d+:\d+(?::\d+)?)｜(.+)$", main, re.M)
    times = [seconds(t) for t, _ in heads]
    check(len(re.findall(r"^# ", text, re.M)) == 1, path.name, "expected one title")
    check(text.startswith(f"# Lecture {i}｜"), path.name, "wrong lecture title")
    check(len(heads) >= 5, path.name, "missing structured sections")
    check(all(b > a for a,b in zip(times, times[1:])), path.name, "section time order")
    check("未进行音视频听校" in text and "来源：" in text, path.name, "missing provenance")
    check("\n## 校注与核验依据" in text, path.name, "missing editorial notes")
    marks = re.findall(r"<!-- (?:source: ([^>]+)|omit: (\S+) \| .+?) -->", main)
    source_times = []
    for group, omitted in marks:
        source_times += [seconds(t.strip()) for t in group.split(",")] if group else [seconds(omitted)]
    check(all(b > a for a,b in zip(source_times, source_times[1:])), path.name, "source order")
    # Retained source groups need actual Chinese content, not just coverage tags.
    for m in re.finditer(r"<!-- source: ([^>]+) -->", main):
        end = main.find("<!--", m.end())
        body = main[m.end(): end if end >= 0 else len(main)]
        check(len(re.findall(r"[\u4e00-\u9fff]", body)) >= 20, path.name,
              f"empty/placeholder source block {m.group(1)}")
    # Check every displayed math block and braces, not just total delimiter parity.
    math_open = False
    math = []
    for line in text.splitlines():
        if line.strip() == "$$":
            if math_open:
                equation = "\n".join(math)
                check(bool(equation.strip()), path.name, "empty equation")
                cleaned = re.sub(r"\\[{}]", "", equation)
                depth = 0
                for c in cleaned:
                    if c == "{": depth += 1
                    if c == "}": depth -= 1
                    check(depth >= 0, path.name, "unbalanced equation brace")
                check(depth == 0, path.name, "unbalanced equation brace")
                math = []
            math_open = not math_open
        elif math_open:
            math.append(line)
    check(not math_open, path.name, "unclosed display math")
    check(not any(ord(c)<32 and c not in "\t\n\r" for c in text), path.name, "control character")
    check("\ufffd" not in text, path.name, "encoding replacement character")
    check(not re.search(r"\b(?:TODO|FIXME|TBD)\b", text), path.name, "unfinished placeholder")
    records.append({"file":path.name, "sections":len(heads),
                    "chinese_characters":len(re.findall(r"[\u4e00-\u9fff]", text)),
                    "display_equations":sum(l.strip()=="$$" for l in text.splitlines())//2})

for path in [ROOT/"README.md", *CONTENT.glob("*.md")]:
    text = path.read_text(encoding="utf-8")
    # Markdown links are not parsed inside fenced code or display math.
    text = re.sub(r"(?ms)^\$\$\s*\n.*?^\$\$\s*$", "", text)
    text = re.sub(r"(?ms)^~~~.*?^~~~\s*$", "", text)
    for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", text):
        if re.match(r"(?:https?://|#)",target):
            continue
        local = unquote(target.split("#",1)[0])
        check((path.parent/local).exists(),path.name,f"broken local link {target}")

report = {"passed":not problems, "files":records, "problems":problems}
(CONTENT/"_audit"/"markdown-verification.json").write_text(
    json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(report,ensure_ascii=False,indent=2))
raise SystemExit(1 if problems else 0)
