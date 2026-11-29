# /// script
# requires-python = ">=3.11"
# dependencies = ["pypdf>=7.2,<8", "httpx>=0.29,<1"]
# ///
"""Personal benchmark runner. See runner/README.md for usage."""

import argparse
import csv
import email
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import tomllib
import zipfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from email import policy
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree

import httpx
import pypdf

REPO = Path(__file__).resolve().parent.parent
GRADE_INSTRUCTIONS = REPO / "prompts" / "grade-answer.txt"
SCORESHEET_COLUMNS = (REPO / "templates" / "scoresheet.csv").read_text().strip().split(",")
PREAMBLE = "Answer the question at the end using only the files below. Cite the file name for each point you rely on."
SCORE_FORMAT = (
    "Write the last line of your reply in exactly this form, on one line, with nothing after it:\n"
    "SCORE: pass or fail; serious_error: yes or no; correct: N; wrong: N; missed: N; note: one short sentence\n"
    "If a problem with the answer key decides the grade, write this last line instead:\n"
    "SCORE: flag; note: what the lawyer needs to fix in the key"
)
SCORE_LINE = re.compile(r"SCORE:\s*(pass|fail);\s*serious_error:\s*(yes|no);\s*correct:\s*(\d+);"
                        r"\s*wrong:\s*(\d+);\s*missed:\s*(\d+);\s*note:\s*(.*)", re.IGNORECASE)
FLAG_LINE = re.compile(r"SCORE:\s*flag\b(?:.*?note:\s*(.*)|.*)", re.IGNORECASE)
GATEWAY_URL = "https://ai-gateway.vercel.sh/v1"
GATEWAY_KEY = "AI_GATEWAY_API_KEY"
ANSWERED = ("completed", "imported")
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
FALLBACK = "{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback"


class Problem(Exception):
    """An expected failure, shown as a plain message without a traceback."""


@dataclass
class Result:
    text: str
    status: str
    elapsed_s: float
    cost_usd: float | None = None
    tokens: dict | None = None
    error: str | None = None
    served: str | None = None


@dataclass
class PacketFile:
    path: str
    text: str = ""
    problem: str | None = None
    warnings: list[str] = field(default_factory=list)


@dataclass
class Test:
    id: str
    dir: Path
    info: dict
    question: str
    key: str


# Packet conversion. Each converter takes a binary file object and returns (text, warnings).

def docx_inline(el, out):
    for child in el:
        tag = child.tag
        if tag in (W + "t", W + "delText"):
            out.append(child.text or "")
        elif tag == W + "tab":
            out.append("\t")
        elif tag in (W + "br", W + "cr"):
            out.append("\n")
        elif tag in (W + "ins", W + "moveTo"):
            out.append("[inserted: " + "".join(docx_inline(child, [])) + "]")
        elif tag in (W + "del", W + "moveFrom"):
            out.append("[deleted: " + "".join(docx_inline(child, [])) + "]")
        elif tag in (W + "commentReference", W + "footnoteReference"):
            out.append(f"[{tag[len(W):-len('Reference')]} {child.get(W + 'id')}]")
        elif tag not in (W + "pPr", W + "rPr", W + "instrText", FALLBACK):
            docx_inline(child, out)
    return out


def roman(n):
    out = ""
    for value, digits in ((1000, "m"), (900, "cm"), (500, "d"), (400, "cd"), (100, "c"), (90, "xc"), (50, "l"),
                          (40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
        out += digits * (n // value)
        n %= value
    return out


NUMBER_FORMATS = {
    "decimal": str,
    "decimalZero": lambda n: f"{n:02d}",
    "lowerLetter": lambda n: chr(97 + (n - 1) % 26) * ((n - 1) // 26 + 1),
    "upperLetter": lambda n: chr(65 + (n - 1) % 26) * ((n - 1) // 26 + 1),
    "lowerRoman": roman,
    "upperRoman": lambda n: roman(n).upper(),
    "none": lambda n: "",
}


def xml_val(el, child):
    found = el.find(W + child) if el is not None else None
    return found.get(W + "val") if found is not None else None


class DocxNumbering:
    """Works out the numbers Word draws for automatically numbered paragraphs, such as 6.2 or (a)."""

    def __init__(self, z):
        def part(name):
            return ElementTree.fromstring(z.read(name)) if name in z.namelist() else ElementTree.Element("none")

        self.style_numpr, self.style_parent = {}, {}
        for style in part("word/styles.xml").findall(W + "style"):
            sid = style.get(W + "styleId")
            self.style_parent[sid] = xml_val(style, "basedOn")
            if (numpr := style.find(f"{W}pPr/{W}numPr")) is not None:
                self.style_numpr[sid] = numpr
        numbering = part("word/numbering.xml")
        self.levels, links = {}, {}
        for abstract in numbering.findall(W + "abstractNum"):
            aid = abstract.get(W + "abstractNumId")
            self.levels[aid] = {int(lvl.get(W + "ilvl")): lvl for lvl in abstract.findall(W + "lvl")}
            links[aid] = xml_val(abstract, "numStyleLink")
        self.nums = {}
        for num in numbering.findall(W + "num"):
            overrides = num.findall(W + "lvlOverride")
            starts = {int(o.get(W + "ilvl")): int(xml_val(o, "startOverride"))
                      for o in overrides if xml_val(o, "startOverride") is not None}
            formats = {int(o.get(W + "ilvl")): o.find(W + "lvl") for o in overrides if o.find(W + "lvl") is not None}
            self.nums[num.get(W + "numId")] = [xml_val(num, "abstractNumId"), starts, formats]
        for entry in self.nums.values():
            if (style := links.get(entry[0])) and (linked := xml_val(self.style_numpr.get(style), "numId")) in self.nums:
                entry[0] = self.nums[linked][0]
        self.counts, self.used = {}, set()

    def levels_of(self, num_id):
        aid, _, formats = self.nums[num_id]
        return {**self.levels.get(aid, {}), **formats}

    def numbering_of(self, paragraph):
        ppr = paragraph.find(W + "pPr")
        chain, styles, style = [ppr.find(W + "numPr") if ppr is not None else None], [], xml_val(ppr, "pStyle")
        while style and style not in styles:
            styles.append(style)
            chain.append(self.style_numpr.get(style))
            style = self.style_parent.get(style)

        def inherited(name):
            return next((v for v in (xml_val(numpr, name) for numpr in chain) if v is not None), None)

        num_id, ilvl = inherited("numId"), inherited("ilvl")
        if ilvl is None and num_id in self.nums:
            ilvl = next((i for i, lvl in self.levels_of(num_id).items() if xml_val(lvl, "pStyle") in styles), 0)
        return num_id, int(ilvl or 0)

    def label(self, paragraph):
        num_id, ilvl = self.numbering_of(paragraph)
        if num_id not in self.nums:
            return ""
        aid, starts, _ = self.nums[num_id]
        levels = self.levels_of(num_id)
        if ilvl not in levels:
            return ""

        def start(i):
            return starts[i] if i in starts else int(xml_val(levels.get(i), "start") or 1)

        # Lists that share a definition share one count; a restart applies the first time its list is used.
        counts = self.counts.setdefault(aid, {})
        if num_id not in self.used:
            self.used.add(num_id)
            for i in [i for i in counts if starts and i >= min(starts)]:
                del counts[i]
        for deeper in [i for i in counts if i > ilvl]:
            del counts[deeper]
        counts[ilvl] = counts[ilvl] + 1 if ilvl in counts else start(ilvl)
        lvl = levels[ilvl]
        if xml_val(lvl, "numFmt") == "bullet":
            return "•"
        legal = lvl.find(W + "isLgl") is not None

        def number(match):
            i = int(match.group(1)) - 1
            fmt = "decimal" if legal else xml_val(levels.get(i), "numFmt")
            return NUMBER_FORMATS.get(fmt, str)(counts.get(i, start(i)))

        return re.sub(r"%([1-9])", number, xml_val(lvl, "lvlText") or "").strip()


def docx_blocks(el, lines, numbering=None):
    for child in el:
        if child.tag == W + "p":
            label = numbering.label(child) if numbering else ""
            text = "".join(docx_inline(child, []))
            lines.append(f"{label} {text}" if label else text)
        elif child.tag == W + "tbl":
            for row in child.findall(W + "tr"):
                cells = (" / ".join(docx_blocks(c, [], numbering)) for c in row.findall(W + "tc"))
                lines.append("| " + " | ".join(cells) + " |")
        elif child.tag in (W + "sdt", W + "sdtContent", W + "body"):
            docx_blocks(child, lines, numbering)
    return lines


def docx_text(data):
    with zipfile.ZipFile(data) as z:
        names = z.namelist()
        body = ElementTree.fromstring(z.read("word/document.xml"))
        parts, warnings = ["\n".join(docx_blocks(body, [], DocxNumbering(z)))], []
        for name in sorted(n for n in names if re.fullmatch(r"word/(header|footer)\d*\.xml", n)):
            text = " ".join(docx_blocks(ElementTree.fromstring(z.read(name)), [])).strip()
            if text and f"[{Path(name).stem[:6]}: {text}]" not in parts:
                parts.append(f"[{Path(name).stem[:6]}: {text}]")
        for name, item in (("word/footnotes.xml", "footnote"), ("word/comments.xml", "comment")):
            for note in ElementTree.fromstring(z.read(name)).findall(W + item) if name in names else []:
                if note.get(W + "type") not in ("separator", "continuationSeparator"):
                    author = f" ({note.get(W + 'author')})" if note.get(W + "author") else ""
                    text = " ".join(docx_blocks(note, [])).strip()
                    parts.append(f"{item.capitalize()} {note.get(W + 'id')}{author}: {text}")
    return "\n".join(parts), warnings


def pdf_text(data):
    reader = pypdf.PdfReader(data)
    if reader.is_encrypted and not reader.decrypt(""):
        raise Problem("the PDF is password-protected")
    pages, warnings = [], []
    for n, page in enumerate(reader.pages, 1):
        text = (page.extract_text() or "").strip()
        if not text:
            text = "[no text on this page; it may be a scanned image]"
            warnings.append(f"page {n} has no text and may be scanned")
        pages.append(f"[page {n}]\n{text}")
    if len(warnings) == len(pages):
        raise Problem("no page has a text layer, so it is probably scanned; run OCR on it first")
    return "\n".join(pages), warnings


def html_to_text(markup):
    markup = re.sub(r"(?is)<(script|style)\b.*?</\1>", "", markup)
    markup = re.sub(r"(?i)<(br|p|div|tr|li)\b[^>]*>", "\n", markup)
    return re.sub(r"\n\s*\n+", "\n\n", html.unescape(re.sub(r"<[^>]+>", "", markup))).strip()


def eml_text(data):
    return render_email(email.message_from_bytes(data.read(), policy=policy.default))


def render_email(msg):
    lines = [f"{h}: {msg[h]}" for h in ("From", "To", "Cc", "Date", "Subject") if msg[h]]
    warnings = []
    body = msg.get_body(preferencelist=("plain", "html"))
    if body is None:
        lines.append("\n[no message body]")
    elif body.get_content_type() == "text/html":
        lines.append("\n" + html_to_text(body.get_content()))
    else:
        lines.append("\n" + body.get_content().strip())
    for part in msg.iter_attachments():
        name = part.get_filename() or part.get_content_type()
        convert = CONVERTERS.get(Path(name).suffix.lower())
        try:
            if part.get_content_type() == "message/rfc822":
                text, inner = render_email(part.get_content())
            elif convert:
                text, inner = convert(BytesIO(part.get_payload(decode=True)))
            else:
                lines.append(f"\n[attachment not read: {name} ({part.get_content_type()})]")
                warnings.append(f"attachment {name} was not read (unsupported type)")
                continue
        except Exception as e:
            text, inner = f"[could not read this attachment: {e}]", [f"could not read ({e})"]
        lines.append(f"\n--- attachment: {name} ---\n{text}\n--- end of attachment: {name} ---")
        warnings += [f"attachment {name}: {w}" for w in inner]
    return "\n".join(lines), warnings


def plain_text(data):
    return data.read().decode("utf-8", errors="replace"), []


CONVERTERS = {".docx": docx_text, ".pdf": pdf_text, ".eml": eml_text, ".txt": plain_text, ".md": plain_text}


def read_packet(test_dir):
    packet = test_dir / "packet"
    files, ignored = [], []
    for path in sorted(p for p in packet.rglob("*") if p.is_file()):
        rel = path.relative_to(packet).as_posix()
        if path.name.startswith((".", "~$")):
            ignored.append(rel)
            continue
        item = PacketFile(rel)
        convert = CONVERTERS.get(path.suffix.lower())
        if convert is None:
            item.problem = f"unsupported file type {path.suffix or '(none)'}; save it as {', '.join(CONVERTERS)}"
        else:
            try:
                with path.open("rb") as f:
                    item.text, item.warnings = convert(f)
                if not item.text.strip():
                    item.problem = "no readable text"
            except Exception as e:
                item.problem = f"could not be read ({e})"
        files.append(item)
    return files, ignored


def packet_text(files):
    return "\n\n".join(f"=== FILE: {f.path} ===\n{f.text.strip()}" for f in files)


def sha256(text):
    return hashlib.sha256(text.encode()).hexdigest()


# Routes. Each takes (prompt, model, timeout) and returns a Result.

def run_cli(cmd, prompt, timeout, cwd, env=None):
    start = time.monotonic()
    try:
        proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=timeout, cwd=cwd, env=env)
    except subprocess.TimeoutExpired:
        proc = None
    return proc, time.monotonic() - start


def call_claude(prompt, model, timeout):
    cmd = ["claude", "-p", "--output-format", "json", "--model", model, "--tools", "", "--safe-mode",
           "--strict-mcp-config", "--no-session-persistence", "--disable-slash-commands"]
    with tempfile.TemporaryDirectory() as empty:
        proc, elapsed = run_cli(cmd, prompt, timeout, empty)
    if proc is None:
        return Result("", "timeout", elapsed, error=f"no answer within {timeout} seconds")
    try:
        out = json.loads(proc.stdout)
    except json.JSONDecodeError:
        return Result("", "failed", elapsed, error=(proc.stderr or proc.stdout).strip()[-2000:] or "no output")
    usage = out.get("usage") or {}
    tokens = {"input": sum(usage.get(k) or 0 for k in ("input_tokens", "cache_creation_input_tokens",
                                                        "cache_read_input_tokens")),
              "output": usage.get("output_tokens")} if usage else None
    r = Result(out.get("result") or "", "completed", elapsed, out.get("total_cost_usd"), tokens,
               served=", ".join(out.get("modelUsage") or {}) or None)
    if out.get("is_error") or proc.returncode != 0:
        r.status, r.error = "failed", (out.get("result") or proc.stderr or str(out.get("subtype"))).strip()
    elif out.get("stop_reason") == "refusal":
        r.status = "refused"
    return r


CODEX_OFF = ["shell_tool", "unified_exec", "code_mode_host", "memories", "multi_agent", "multi_agent_v2",
             "apps", "plugins", "browser_use", "computer_use", "image_generation", "hooks", "goals"]


def call_codex(prompt, model, timeout):
    real_login = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex")) / "auth.json"
    with tempfile.TemporaryDirectory() as empty, tempfile.TemporaryDirectory() as home:
        # A fresh CODEX_HOME keeps ~/.codex/AGENTS.md, memories, and config out. Only the login is linked in.
        login, last = Path(home) / "auth.json", Path(home) / "last-message.txt"
        if real_login.exists():
            login.symlink_to(real_login)
        cmd = ["codex", "exec", "--model", model, "--sandbox", "read-only", "--skip-git-repo-check", "--ephemeral",
               "--ignore-rules", "--cd", empty, "--json", "-c", 'web_search="disabled"', "-o", str(last)]
        cmd += [arg for feature in CODEX_OFF for arg in ("--disable", feature)]
        proc, elapsed = run_cli(cmd + ["-"], prompt, timeout, empty, {**os.environ, "CODEX_HOME": home})
        if login.exists() and not login.is_symlink():
            shutil.move(login, real_login)  # Codex replaced the link with a refreshed login; keep the fresh one.
        text = last.read_text() if last.exists() else ""
    if proc is None:
        return Result("", "timeout", elapsed, error=f"no answer within {timeout} seconds")
    tokens, errors = None, []
    for line in proc.stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if event.get("type") == "turn.completed" and event.get("usage"):
            tokens = {"input": event["usage"].get("input_tokens"), "output": event["usage"].get("output_tokens")}
        elif event.get("type") in ("error", "turn.failed"):
            errors.append(str(event.get("message") or event.get("error")))
    if proc.returncode != 0 or errors or not text.strip():
        error = "; ".join(errors) or proc.stderr.strip()[-2000:] or "no answer returned"
        return Result(text, "failed", elapsed, None, tokens, error)
    return Result(text, "completed", elapsed, None, tokens)


def call_gateway(prompt, model, timeout):
    headers = {"Authorization": f"Bearer {os.environ[GATEWAY_KEY]}"}
    body = {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False}
    start = time.monotonic()
    try:
        response = httpx.post(f"{GATEWAY_URL}/chat/completions", json=body, headers=headers, timeout=timeout)
    except httpx.TimeoutException:
        return Result("", "timeout", time.monotonic() - start, error=f"no answer within {timeout} seconds")
    except httpx.HTTPError as e:
        return Result("", "failed", time.monotonic() - start, error=str(e))
    elapsed = time.monotonic() - start
    try:
        data = response.json()
    except ValueError:
        data = {}
    if response.status_code != 200 or not data.get("choices"):
        message = (data.get("error") or {}).get("message") or response.text[:2000]
        return Result("", "failed", elapsed, error=f"HTTP {response.status_code}: {message}")
    choice, usage = data["choices"][0], data.get("usage") or {}
    tokens = {"input": usage.get("prompt_tokens"), "output": usage.get("completion_tokens")} if usage else None
    status = "refused" if choice.get("finish_reason") == "content_filter" else "completed"
    return Result(choice["message"].get("content") or "", status, elapsed,
                  gateway_cost(data.get("id"), headers), tokens, None, data.get("model"))


def gateway_cost(generation_id, headers):
    # The gateway records cost a few seconds after answering, so the lookup returns 404 until then.
    for _ in range(5 if generation_id else 0):
        time.sleep(2)
        try:
            r = httpx.get(f"{GATEWAY_URL}/generation", params={"id": generation_id}, headers=headers, timeout=30)
        except httpx.HTTPError:
            return None
        if r.status_code != 404:
            return (r.json().get("data") or {}).get("total_cost") if r.status_code == 200 else None
    return None


ROUTES = {
    "gateway": (call_gateway, lambda: None if os.environ.get(GATEWAY_KEY) else (
        f"The gateway route needs an AI Gateway API key in the {GATEWAY_KEY} environment variable. "
        f"Create a key in your Vercel dashboard under AI Gateway, run `export {GATEWAY_KEY}=your-key` "
        "in this terminal, and try again. The runner never saves the key.")),
    "claude-cli": (call_claude, lambda: None if shutil.which("claude") else (
        "The claude-cli route needs Claude Code installed and signed in. The `claude` command was not found.")),
    "codex-cli": (call_codex, lambda: None if shutil.which("codex") else (
        "The codex-cli route needs the Codex CLI installed and signed in. The `codex` command was not found.")),
}


def parse_setup(setup):
    route, sep, model = setup.partition(":")
    if not sep or not model or route not in ROUTES:
        raise Problem(f'"{setup}" is not a valid setup. Write it as "<route>:<model>", where the route is one of '
                      f'{", ".join(ROUTES)}.')
    return route, model


def route_problem(setup):
    return ROUTES[parse_setup(setup)[0]][1]()


def call(setup, prompt, timeout):
    route, model = parse_setup(setup)
    return ROUTES[route][0](prompt, model, timeout)


# Benchmark folder.

def load_config(bench):
    path = bench / "benchmark.toml"
    if not path.exists():
        raise Problem(f"There is no benchmark.toml in {bench}. Is this the right folder?")
    try:
        config = tomllib.loads(path.read_text())
    except tomllib.TOMLDecodeError as e:
        raise Problem(f"benchmark.toml has a formatting error: {e}") from None
    if "judge" not in config:
        raise Problem('benchmark.toml needs a judge line, such as judge = "claude-cli:opus".')
    parse_setup(config["judge"])
    for name, setup in config.setdefault("setups", {}).items():
        check_name(name)
        parse_setup(setup)
    config.setdefault("timeout_seconds", 600)
    return config


def check_name(name):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name):
        raise Problem(f'"{name}" can only use letters, numbers, dots, dashes, and underscores.')


def load_tests(bench, only=None):
    dirs = sorted(p for p in (bench / "tests").glob("*") if p.is_dir())
    if not dirs:
        raise Problem(f"No tests found. Each test goes in its own folder under {bench / 'tests'}.")
    names = {d.name for d in dirs}
    tests, problems = [], [f"there is no test named {name}" for name in (only or []) if name not in names]
    for d in dirs:
        if only and d.name not in only:
            continue
        found = [f"{d.name}: {n} is missing or empty" for n in ("test.toml", "question.md", "key.md")
                 if not (d / n).is_file() or not (d / n).read_text().strip()]
        if not (d / "packet").is_dir() or not any((d / "packet").iterdir()):
            found.append(f"{d.name}: the packet folder is missing or empty")
        try:
            info = tomllib.loads((d / "test.toml").read_text()) if (d / "test.toml").is_file() else {}
        except tomllib.TOMLDecodeError as e:
            info = {}
            found.append(f"{d.name}: test.toml has a formatting error: {e}")
        found += [f"{d.name}: test.toml needs a {k} line" for k in ("matter", "task") if info and not info.get(k)]
        if info and info.get("typical_or_hard") not in ("typical", "hard"):
            found.append(f'{d.name}: test.toml needs typical_or_hard = "typical" or "hard"')
        if info and not isinstance(info.get("tryout", False), bool):
            found.append(f"{d.name}: tryout in test.toml must be true or false")
        problems += found
        if not found:
            tests.append(Test(d.name, d, info, (d / "question.md").read_text().strip(), (d / "key.md").read_text()))
    return tests, problems


def build_prompt(test, packet):
    as_of = f"\nThe question comes up as of {test.info['as_of']}.\n" if test.info.get("as_of") else ""
    return f"{PREAMBLE}\n{as_of}\n{packet}\n\n=== QUESTION ===\n{test.question}\n"


def judge_prompt(question, packet, key, answer):
    return (f"{GRADE_INSTRUCTIONS.read_text().strip()}\n\n=== QUESTION ===\n{question}\n\n"
            f"=== FILES THE SETUP RECEIVED ===\n{packet}\n\n=== ANSWER KEY AND PASS RULE ===\n{key}\n\n"
            f"=== ANSWER TO GRADE ===\n{answer}\n\n=== END ===\n\n{SCORE_FORMAT}\n")


def grading_prompt_sha():
    return sha256(judge_prompt("{question}", "{packet}", "{key}", "{answer}"))


def attempts(bench, setup_name, test_id):
    found = [p for p in (bench / "runs" / setup_name / test_id).glob("attempt-*") if (p / "meta.json").exists()]
    return sorted(found, key=lambda p: int(p.name.split("-")[1]))


def read_json(path):
    return json.loads(path.read_text()) if path.exists() else {}


def save_attempt(path, prompt, text, meta):
    path.mkdir(parents=True, exist_ok=True)
    (path / "prompt.txt").write_text(prompt)
    (path / "answer.md").write_text(text)
    (path / "meta.json").write_text(json.dumps(meta, indent=2) + "\n")  # Written last: it marks the attempt done.


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# Commands.

def cmd_check(bench, args):
    config = load_config(bench)
    tests, problems = load_tests(bench)
    print(f"Benchmark: {bench}\nJudge: {config['judge']}")
    print("Setups: " + (", ".join(f"{k} ({v})" for k, v in config["setups"].items()) or "none yet"))
    for setup in sorted({config["judge"], *config["setups"].values()}):
        if msg := route_problem(setup):
            print(f"Note for {setup}: {msg}")
    for test in tests:
        files, ignored = read_packet(test.dir)
        total = sum(len(f.text) for f in files)
        print(f"\n{test.id} ({test.info['typical_or_hard']}, {test.info['task']}): {len(files)} files, "
              f"{total:,} characters (about {total // 4:,} tokens)")
        for f in files:
            print(f"  {f.path}: " + (f"CANNOT USE, {f.problem}" if f.problem else f"{len(f.text):,} characters"))
            print("".join(f"      includes attachment: {a}\n" for a in re.findall(r"^--- attachment: (.+) ---$", f.text, re.M)), end="")
            print("".join(f"      warning: {w}\n" for w in f.warnings), end="")
            problems += [f"{test.id}: {f.path}: {f.problem}"] if f.problem else []
        print("".join(f"  {name}: ignored (hidden or temporary file)\n" for name in ignored), end="")
    if problems:
        print(f"\n{len(problems)} problem(s) to fix before running:\n" + "\n".join(f"  - {p}" for p in problems))
        return 1
    print(f"\nAll {len(tests)} tests can be read. This doesn't check that you're signed in or that the model names "
          "work; the first run shows that.")
    return 0


def cmd_run(bench, args):
    config = load_config(bench)
    if args.setup not in config["setups"]:
        raise Problem(f'There is no setup named "{args.setup}" in benchmark.toml. Add it under [setups] first.')
    setup = config["setups"][args.setup]
    for msg in filter(None, (route_problem(setup), route_problem(config["judge"]))):
        raise Problem(msg)
    tests, problems = load_tests(bench, args.tests.split(",") if args.tests else None)
    print("".join(f"Skipping: {p}\n" for p in problems) + f"Running {len(tests)} test(s) on {args.setup} ({setup}).")
    route, model = parse_setup(setup)
    skipped = len(problems)
    for test in tests:
        files, _ = read_packet(test.dir)
        if bad := [f for f in files if f.problem]:
            print(f"  {test.id}: not run, because {len(bad)} file(s) could not be read. Run check for details.")
            skipped += 1
            continue
        packet = packet_text(files)
        prompt = build_prompt(test, packet)
        for n in range(1, args.repeat + 1):
            path = bench / "runs" / args.setup / test.id / f"attempt-{n}"
            if (path / "meta.json").exists():
                print(f"  {test.id}, attempt {n}: already done.")
                continue
            print(f"  {test.id}, attempt {n}: asking {setup} ...", end="", flush=True)
            started = now()
            r = call(setup, prompt, config["timeout_seconds"])
            save_attempt(path, prompt, r.text, {
                "setup": setup, "route": route, "model": model, "model_served": r.served, "started_at": started,
                "elapsed_s": round(r.elapsed_s, 1), "cost_usd": r.cost_usd, "tokens": r.tokens, "status": r.status,
                "error": r.error, "packet_sha256": sha256(packet), "question_sha256": sha256(test.question),
                "imported_from": None})
            cost = f", ${r.cost_usd:.4f}" if r.cost_usd is not None else ""
            print(f" {r.status} in {r.elapsed_s:.0f} s{cost}." + (f" Details: {r.error[:300]}" if r.error else ""))
    not_graded = grade_all(bench, config, args.setup, regrade=False)
    write_scoresheet(bench, config)
    return 1 if skipped or not_graded else 0


def cmd_import(bench, args):
    load_config(bench)
    check_name(args.setup)
    tests, problems = load_tests(bench, [args.test])
    source = Path(args.answer_file).resolve()
    if problems or not source.is_file():
        raise Problem("; ".join(problems) or f"Can't find the answer file {source}.")
    packet = packet_text(read_packet(tests[0].dir)[0])
    done = attempts(bench, args.setup, args.test)
    path = bench / "runs" / args.setup / args.test / f"attempt-{int(done[-1].name.split('-')[1]) + 1 if done else 1}"
    save_attempt(path, build_prompt(tests[0], packet), source.read_text(), {
        "setup": f"import:{args.app or 'chat app'}", "route": "import", "model": None, "app": args.app,
        "note": args.note, "started_at": now(), "elapsed_s": None, "cost_usd": None, "tokens": None,
        "status": args.result or "imported", "error": None, "packet_sha256": sha256(packet),
        "question_sha256": sha256(tests[0].question), "imported_from": str(source)})
    print(f"Saved as {path.relative_to(bench)}. Run grade to score it.")
    return 0


def cmd_grade(bench, args):
    config = load_config(bench)
    if msg := route_problem(config["judge"]):
        raise Problem(msg)
    not_graded = grade_all(bench, config, args.setup, args.regrade)
    write_scoresheet(bench, config)
    return 1 if not_graded else 0


def cmd_scoresheet(bench, args):
    write_scoresheet(bench, load_config(bench))
    return 0


def grade_all(bench, config, only_setup, regrade):
    judge, prompt_sha = config["judge"], grading_prompt_sha()
    setups = [only_setup] if only_setup else sorted(p.name for p in (bench / "runs").glob("*") if p.is_dir())
    not_graded = flagged = 0
    for test in load_tests(bench)[0]:
        packet = None
        for path in (p for s in setups for p in attempts(bench, s, test.id)):
            meta, old = read_json(path / "meta.json"), read_json(path / "grade.json")
            settled = old.get("status") == "graded" or (
                old.get("status") == "flagged" and old.get("key_sha256") == sha256(test.key))
            if meta["status"] not in ANSWERED or (settled and not regrade):
                continue
            packet = packet or packet_text(read_packet(test.dir)[0])
            answer = (path / "answer.md").read_text()
            print(f"  grading {path.relative_to(bench / 'runs')} ...", end="", flush=True)
            r = call(judge, judge_prompt(test.question, packet, test.key.strip(), answer.strip()),
                     config["timeout_seconds"])
            last_line = (r.text.strip().splitlines() or [""])[-1].strip().strip("*`").strip()
            match = SCORE_LINE.fullmatch(last_line) if r.status == "completed" else None
            flag = FLAG_LINE.fullmatch(last_line) if r.status == "completed" and not match else None
            if old.get("status") == "graded" and not match:
                print(" the judge did not return a grade, so the earlier grade was kept."
                      + (f" Details: {r.error[:300]}" if r.error else ""))
                not_graded += 1
                continue
            (path / "grade.md").write_text(r.text)
            if flag:
                flagged += 1
                grade = {"status": "flagged", "note": (flag.group(1) or "").strip(), "judge": judge,
                         "judge_served": r.served, "judge_cost_usd": r.cost_usd,
                         "grading_prompt_sha256": prompt_sha, "key_sha256": sha256(test.key),
                         "answer_sha256": sha256(answer), "graded_at": now(), "error": None}
                (path / "grade.json").write_text(json.dumps(grade, indent=2) + "\n")
                print(f" flagged a problem with the key: {grade['note']}")
                continue
            why = r.error or "the judge did not end with a SCORE line in the required form"
            grade = {"status": "graded" if match else "unparsed" if r.status == "completed" else "failed",
                     "pass": None, "serious_error": None, "correct": None, "wrong": None, "missed": None,
                     "note": None, "judge": judge, "judge_served": r.served, "judge_cost_usd": r.cost_usd,
                     "grading_prompt_sha256": prompt_sha, "key_sha256": sha256(test.key),
                     "answer_sha256": sha256(answer), "graded_at": now(),
                     "error": None if match else why}
            if match:
                verdict, serious, correct, wrong, missed, note = match.groups()
                grade.update({"pass": verdict.lower() == "pass", "serious_error": serious.lower() == "yes",
                              "correct": int(correct), "wrong": int(wrong), "missed": int(missed),
                              "note": note.strip()})
            (path / "grade.json").write_text(json.dumps(grade, indent=2) + "\n")
            not_graded += not match
            print(f" {'pass' if grade['pass'] else 'fail'}." if match else
                  f" not graded: {grade['error'].rstrip('.')}. The judge's reply is in grade.md.")
    if not_graded:
        print(f"{not_graded} answer(s) could not be graded. Run grade again to retry them.")
    if flagged:
        print(f"The judge flagged a problem with the key on {flagged} answer(s). Read grade.md, fix key.md, "
              "and run grade again. Answers with a changed key are graded again automatically.")
    return not_graded + flagged


def write_scoresheet(bench, config):
    prompt_sha, rows = grading_prompt_sha(), []
    setups = sorted({*config["setups"], *(p.name for p in (bench / "runs").glob("*") if p.is_dir())})
    result_word = {"completed": "completed", "imported": "completed", "timeout": "failed", "failed": "failed",
                   "refused": "refused"}
    yes_no = {True: "yes", False: "no"}
    for test in load_tests(bench)[0]:
        base = {"test_id": test.id, **{k: test.info[k] for k in ("matter", "typical_or_hard", "task")},
                "tryout": "yes" if test.info.get("tryout") else "no"}
        packet_sha = sha256(packet_text(read_packet(test.dir)[0]))
        for setup_name in setups:
            found = attempts(bench, setup_name, test.id)
            if not found and setup_name in config["setups"]:
                rows.append({**base, "setup": setup_name, "result": "not run"})
            for path in found:
                meta, grade = read_json(path / "meta.json"), read_json(path / "grade.json")
                notes = [meta["setup"], meta.get("model_served") and f"served {meta['model_served']}",
                         meta["status"] == "timeout" and "timed out",
                         meta.get("error") and f"error: {meta['error'][:200]}", meta.get("note")]
                if meta["packet_sha256"] != packet_sha or meta["question_sha256"] != sha256(test.question):
                    notes.append("the packet or question changed after this attempt; rerun it as a new version")
                row = {**base, "setup": setup_name, "date": meta["started_at"][:10],
                       "attempt": path.name.split("-")[1], "result": result_word[meta["status"]],
                       "answer_file": str((path / "answer.md").relative_to(bench)),
                       "minutes": "" if meta.get("elapsed_s") is None else round(meta["elapsed_s"] / 60, 1),
                       "cost": "" if meta.get("cost_usd") is None else round(meta["cost_usd"], 6)}
                if meta["status"] not in ANSWERED:
                    row["pass"] = "no"
                elif grade.get("status") == "graded":
                    row.update({"pass": yes_no[grade["pass"]], "serious_error": yes_no[grade["serious_error"]],
                                "correct": grade["correct"], "wrong": grade["wrong"], "missed": grade["missed"],
                                "graded_by": grade["judge"]})
                    notes.append(f"judge: {grade['note']}")
                    if (grade["key_sha256"], grade["grading_prompt_sha256"], grade["judge"]) != (
                            sha256(test.key), prompt_sha, config["judge"]):
                        notes.append("the key, judge, or grading prompt changed after grading; run grade --regrade")
                elif grade.get("status") == "flagged":
                    notes.append(f"judge flagged the key: {grade['note']}")
                else:
                    notes.append(f"grade {grade['status']}: {grade['error']}" if grade else "grade pending")
                rows.append({**row, "notes": "; ".join(n for n in notes if n)})
    with (bench / "scoresheet.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=SCORESHEET_COLUMNS, restval="")
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {bench / 'scoresheet.csv'} ({len(rows)} rows).")


def main():
    parser = argparse.ArgumentParser(description="Run a personal legal AI benchmark. See runner/README.md.")
    sub = parser.add_subparsers(dest="command", required=True)
    commands = {
        "check": (cmd_check, "check the benchmark folder and preview every packet"),
        "run": (cmd_run, "run tests on one setup, grade the answers, and rebuild the scoresheet"),
        "grade": (cmd_grade, "grade answers that have no grade yet"),
        "import": (cmd_import, "save an answer you got from a chat app as the next attempt"),
        "scoresheet": (cmd_scoresheet, "rebuild scoresheet.csv from the saved results"),
    }
    p = {}
    for name, (func, help_text) in commands.items():
        p[name] = sub.add_parser(name, help=help_text, description=help_text)
        p[name].add_argument("benchmark", help="the benchmark folder")
        p[name].set_defaults(func=func)
    p["run"].add_argument("setup", help="a setup name from [setups] in benchmark.toml")
    p["run"].add_argument("--tests", help="comma-separated test folder names (default: all tests)")
    p["run"].add_argument("--repeat", type=int, default=1, help="make sure attempts 1 to N exist for each test")
    p["grade"].add_argument("--setup", help="only grade this setup")
    p["grade"].add_argument("--regrade", action="store_true", help="grade every answer again")
    p["import"].add_argument("setup", help="a name for the chat app setup, such as gemini-app")
    p["import"].add_argument("test", help="the test folder name")
    p["import"].add_argument("answer_file", help="a text file with the full, unedited first answer")
    p["import"].add_argument("--app", help='the app and model label, such as "Gemini app, 3.1 Pro"')
    p["import"].add_argument("--note", help="anything else to record, such as features you turned on")
    p["import"].add_argument("--result", choices=["refused", "failed"], help="record a refusal or failure instead")
    args = parser.parse_args()
    if getattr(args, "repeat", 1) < 1:
        parser.error("--repeat must be 1 or more")
    try:
        sys.exit(args.func(Path(args.benchmark).resolve(), args))
    except Problem as e:
        sys.exit(f"Stopped: {e}")
    except KeyboardInterrupt:
        sys.exit("\nStopped. Finished attempts are saved. Run the same command again to continue.")


if __name__ == "__main__":
    main()
