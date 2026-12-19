"""Check Markdown structure, LaTeX (display & inline), comments, source order and local links.

This is structural validation; semantic fidelity requires reading both sources
and the edited text. It deliberately does not infer fidelity from word counts.
"""
import json
import re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
AUDIT = CONTENT / "_audit"
problems = []
records = []

FENCE_RE = re.compile(r"(?ms)^(?:~~~|```).*?^(?:~~~|```)\s*$")
DISPLAY_MATH_RE = re.compile(r"(?ms)^\$\$\s*\n.*?^\$\$\s*$")
INLINE_CODE_RE = re.compile(r"`[^`]+`")
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
TIMESTAMP_RE = re.compile(r"^\d{1,2}:\d{2}(?::\d{2})?$")
LEFT_RE = re.compile(r"\\left(?![a-zA-Z])")
RIGHT_RE = re.compile(r"\\right(?![a-zA-Z])")
ENV_RE = re.compile(r"\\(begin|end)\{([^}]+)\}")


def check(ok, where, message):
    if not ok:
        problems.append(f"{where}: {message}")


def seconds(s):
    n = 0
    for part in s.split(":"):
        n = 60 * n + int(part)
    return n


def check_braces(equation, where, label):
    cleaned = re.sub(r"\\[{}]", "", equation)
    depth = 0
    for c in cleaned:
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            check(depth >= 0, where, f"unbalanced {label} brace")
    check(depth == 0, where, f"unbalanced {label} brace")


def check_latex_delimiters(equation, where, label):
    left_n = len(LEFT_RE.findall(equation))
    right_n = len(RIGHT_RE.findall(equation))
    check(left_n == right_n, where,
          f"{label} \\left/\\right mismatch ({left_n} vs {right_n})")
    stack = []
    for m in ENV_RE.finditer(equation):
        kind, env = m.group(1), m.group(2)
        if kind == "begin":
            stack.append(env)
        else:
            if not stack or stack.pop() != env:
                check(False, where, f"{label} mismatched \\end{{{env}}}")
    check(not stack, where, f"{label} unclosed \\begin{{{', '.join(stack)}}}")


def strip_non_prose(text):
    """Remove fenced code, display math, inline code and HTML comments."""
    cleaned = FENCE_RE.sub("", text)
    cleaned = DISPLAY_MATH_RE.sub("", cleaned)
    cleaned = INLINE_CODE_RE.sub("", cleaned)
    cleaned = HTML_COMMENT_RE.sub("", cleaned)
    return cleaned


def check_inline_math(text, where):
    prose = strip_non_prose(text)
    for line in prose.splitlines():
        if "$$" in line:
            check(False, where, f"stray inline $$: {line.strip()[:60]}")
    dollars = re.findall(r"(?<!\\)\$", prose)
    check(len(dollars) % 2 == 0, where,
          f"odd number of unescaped inline '$' ({len(dollars)})")
    if len(dollars) % 2 != 0:
        return 0
    spans = list(re.finditer(r"(?<!\\)\$(.+?)(?<!\\)\$", prose, re.S))
    for m in spans:
        expr = m.group(1)
        snippet = expr.replace("\n", " ")[:40]
        check(bool(expr.strip()), where, "empty inline math")
        if not expr.strip():
            continue
        check(not expr[0].isspace() and not expr[-1].isspace(), where,
              f"leading/trailing whitespace in inline math: ${snippet}$")
        check("\n\n" not in expr, where,
              f"blank line inside inline math: ${snippet}$")
        check(not re.search(r"[\u4e00-\u9fff]", expr), where,
              f"raw CJK characters inside inline math: ${snippet}$")
        check_braces(expr, where, f"inline equation '${snippet}$'")
        check_latex_delimiters(expr, where, f"inline equation '${snippet}$'")
    return len(spans)


def check_html_comments(text, where):
    no_code = INLINE_CODE_RE.sub("", FENCE_RE.sub("", text))
    opens = len(re.findall(r"<!--", no_code))
    closes = len(re.findall(r"-->", no_code))
    check(opens == closes, where,
          f"unclosed/unmatched HTML comment ({opens} '<!--' vs {closes} '-->')")


for i in range(1, 12):
    path = CONTENT / f"lecture-{i}.md"
    text = path.read_text(encoding="utf-8")
    main = text.split("\n## 校注与核验依据", 1)[0]
    heads = re.findall(r"^## (\d+:\d+(?::\d+)?)｜(.+)$", main, re.M)
    times = [seconds(t) for t, _ in heads]
    check(len(re.findall(r"^# ", text, re.M)) == 1, path.name, "expected one title")
    check(text.startswith(f"# Lecture {i}｜"), path.name, "wrong lecture title")
    check(len(heads) >= 5, path.name, "missing structured sections")
    check(all(b > a for a, b in zip(times, times[1:])), path.name, "section time order")
    check("未进行音视频听校" in text and "来源：" in text, path.name, "missing provenance")
    check("\n## 校注与核验依据" in text, path.name, "missing editorial notes")
    check_html_comments(text, path.name)
    marks = re.findall(r"<!-- (?:source: ([^>]+)|omit: (\S+) \| .+?) -->", main)
    source_times = []
    for group, omitted in marks:
        raw_stamps = [t.strip() for t in group.split(",")] if group else [omitted]
        for s in raw_stamps:
            check(bool(TIMESTAMP_RE.match(s)), path.name, f"invalid source timestamp '{s}'")
            if TIMESTAMP_RE.match(s):
                source_times.append(seconds(s))
    check(all(b > a for a, b in zip(source_times, source_times[1:])), path.name, "source order")
    # Retained source groups need actual Chinese content, not just coverage tags.
    for m in re.finditer(r"<!-- source: ([^>]+) -->", main):
        end = main.find("<!--", m.end())
        body = main[m.end(): end if end >= 0 else len(main)]
        check(len(re.findall(r"[\u4e00-\u9fff]", body)) >= 20, path.name,
              f"empty/placeholder source block {m.group(1)}")
    # Check every displayed math block: non-empty, braces, \left/\right, \begin/\end.
    math_open = False
    math = []
    for line in text.splitlines():
        if line.strip() == "$$":
            if math_open:
                equation = "\n".join(math)
                check(bool(equation.strip()), path.name, "empty equation")
                check_braces(equation, path.name, "equation")
                check_latex_delimiters(equation, path.name, "equation")
                math = []
            math_open = not math_open
        elif math_open:
            math.append(line)
    check(not math_open, path.name, "unclosed display math")
    inline_count = check_inline_math(text, path.name)
    check(not any(ord(c) < 32 and c not in "\t\n\r" for c in text), path.name, "control character")
    check("\ufffd" not in text, path.name, "encoding replacement character")
    check(not re.search(r"\b(?:TODO|FIXME|TBD)\b", text), path.name, "unfinished placeholder")
    records.append({
        "file": path.name,
        "sections": len(heads),
        "chinese_characters": len(re.findall(r"[\u4e00-\u9fff]", text)),
        "display_equations": sum(l.strip() == "$$" for l in text.splitlines()) // 2,
        "inline_equations": inline_count,
    })

link_targets = [ROOT / "README.md", *sorted(CONTENT.glob("*.md"))]
if (AUDIT / "REVIEW.md").exists():
    link_targets.append(AUDIT / "REVIEW.md")

for path in link_targets:
    text = path.read_text(encoding="utf-8")
    # Also verify non-lecture markdown docs don't have broken HTML comments or inline math.
    if path.parent != CONTENT or path.name == "README.md":
        check_html_comments(text, path.name)
        check_inline_math(text, path.name)
    # Markdown links are not parsed inside fenced code, inline code, or display math.
    cleaned = strip_non_prose(text)
    for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", cleaned):
        if re.match(r"(?:https?://|#)", target):
            continue
        local = unquote(target.split("#", 1)[0])
        check((path.parent / local).exists(), path.name, f"broken local link {target}")

report = {"passed": not problems, "files": records, "problems": problems}
(AUDIT / "markdown-verification.json").write_text(
    json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=2))
raise SystemExit(1 if problems else 0)
