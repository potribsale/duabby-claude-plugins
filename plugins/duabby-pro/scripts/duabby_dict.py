#!/usr/bin/env python3
"""dUAbby pronunciation dictionary: check a dictionary, apply it to a text.

A dictionary is a Markdown file with a table (see skills/pronunciation-dictionary):

    | Написання | Вимова | Оригінал | Примітка |
    |---|---|---|---|
    | Лі Вей | Лі Ве+й | 李伟 | головний герой |
    | замок | ? | | омограф: за+мок — палац, замо+к — на дверях |

Вимова: empty = keep spelling (only for consistent translation),
"?" = homograph, decide by context, anything else = what the voice must read.

Usage:
    duabby_dict.py check DICT.md [DICT.md ...]
    duabby_dict.py apply DICT.md [DICT.md ...] [--in FILE] [--out FILE] [--report FILE]
    duabby_dict.py rows DICT.md [DICT.md ...] [--out FILE]

`rows` prints the dictionaries as the JSON array the dUAbby Pro server takes in
the `dictionary` field of estimate_price, tts and create_job (common first,
series last: the server lets a later row replace an earlier one entirely).

`apply` reads the text (stdin by default), writes the text with the dictionary
applied (stdout by default) and a report in Ukrainian (stderr by default).
Later dictionaries override earlier ones (common first, series last).
Standard library only.
"""
import argparse
import json
import re
import sys

VOWELS = set("аеєиіїоуюяАЕЄИІЇОУЮЯaeiouyAEIOUY")
STEM_DROP = set("аеєиіїоуюяйь")
# Ukrainian case endings used to recognise inflected forms of names/terms.
ENDINGS = {
    "", "а", "я", "у", "ю", "і", "ї", "е", "є", "о", "и", "ові", "еві", "єві",
    "ою", "ею", "єю", "ом", "ем", "єм", "ам", "ям", "ами", "ями", "ах", "ях",
    "ів", "їв", "ей", "ий", "ого", "ому", "им", "ій",
}
CUE_RE = re.compile(r"\[\[.*?\]\]")
WORD_RE = re.compile(r"[\w'’ʼ+\-]+", re.UNICODE)
HEADER_WORDS = {"написання", "term", "spelling", "слово"}
# Limits of the dUAbby Pro server (the `dictionary` field): a file that passes
# `check` is accepted there.
MAX_ROWS, MAX_CELL, MAX_NOTE = 500, 80, 200
FORBIDDEN = set("=#|[]")


class Entry:
    def __init__(self, term, say, source, note, origin, line):
        self.term, self.say, self.source, self.note = term, say, source, note
        self.origin, self.line = origin, line

    @property
    def homograph(self):
        return self.say == "?"

    @property
    def spelling_only(self):
        return self.say == ""


def read_dictionary(path):
    entries, meta = [], {}
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    i = 0
    if lines and lines[0].strip() == "---":
        i = 1
        while i < len(lines) and lines[i].strip() != "---":
            if ":" in lines[i]:
                k, v = lines[i].split(":", 1)
                meta[k.strip()] = v.strip()
            i += 1
        i += 1
    for n in range(i, len(lines)):
        row = lines[n].strip()
        if not row.startswith("|"):
            continue
        cells = [c.strip() for c in row.strip("|").split("|")]
        if all(re.fullmatch(r":?-{2,}:?", c) or c == "" for c in cells):
            continue
        if cells[0].lower() in HEADER_WORDS:
            continue
        cells += [""] * (4 - len(cells))
        term, say, source, note = cells[:4]
        if not term:
            continue
        entries.append(Entry(term, say, source, note, path, n + 1))
    return meta, entries


def strip_marks(s):
    return s.replace("+", "")


def check(entries):
    problems, seen = [], {}
    for e in entries:
        where = f"{e.origin}:{e.line}"
        key = e.term.lower()
        if key in seen and seen[key].say != e.say and seen[key].origin == e.origin:
            problems.append(f"{where}: «{e.term}» уже є в рядку {seen[key].line} з іншою вимовою")
        seen[key] = e
        for name, cell, limit in (("Написання", e.term, MAX_CELL), ("Вимова", e.say, MAX_CELL),
                                  ("Оригінал", e.source, MAX_CELL), ("Примітка", e.note, MAX_NOTE)):
            if len(cell) > limit:
                problems.append(f"{where}: «{name}» довша за {limit} знаків — сервер не прийме")
            if name != "Примітка" and FORBIDDEN & set(cell):
                problems.append(f"{where}: у «{name}» є знак із «= # | [ ]» — сервер не прийме")
        if not (e.homograph or e.spelling_only):
            grow = max(3 * len(e.term), len(e.term) + 40)
            if len(strip_marks(e.say)) > grow:
                problems.append(f"{where}: вимова «{e.term}» довша за дозволене ({grow} знаків) — сервер не прийме")
        if e.homograph or e.spelling_only:
            if e.homograph and not e.note:
                problems.append(f"{where}: омограф «{e.term}» без примітки — допиши варіанти наголосу")
            continue
        for word in e.say.split():
            if word.count("+") > 1:
                problems.append(f"{where}: у «{word}» більше одного «+»")
            for m in re.finditer(r"\+", word):
                prev = word[m.start() - 1] if m.start() > 0 else ""
                if prev not in VOWELS:
                    problems.append(f"{where}: «+» у «{word}» стоїть не після голосної")
        if "+" in e.term:
            problems.append(f"{where}: у стовпці «Написання» не має бути «+» — наголос пиши у «Вимові»")
    if len(entries) > MAX_ROWS:
        problems.append(f"рядків {len(entries)} — сервер приймає до {MAX_ROWS} (разом зі спільним словником)")
    return problems


def server_rows(entries):
    """Rows for the server's `dictionary` field, in file order (a later row replaces an earlier one there)."""
    rows = []
    for e in entries:
        row = {"spelling": e.term}
        if e.say:
            row["pronunciation"] = e.say
        if e.source:
            row["original"] = e.source
        if e.note:
            row["note"] = e.note
        rows.append(row)
    return rows


class Rule:
    """One word of a dictionary entry, or a whole phrase."""

    def __init__(self, base, target, entry):
        self.base, self.target, self.entry = base.lower(), target, entry
        self.stress_only = strip_marks(target).lower() == self.base and "+" in target
        stem = self.base[:-1] if self.base and self.base[-1] in STEM_DROP else self.base
        plus = target.find("+")
        # Inflected forms only when the stressed vowel lies inside the stem.
        self.stem = stem if self.stress_only and 0 < plus <= len(stem) and len(stem) >= 2 else None

    def inflect(self, token):
        """Stress-marked inflected form of token, or None."""
        low = token.lower()
        if self.stem is None or low == self.base or not low.startswith(self.stem):
            return None
        if low[len(self.stem):] not in ENDINGS:
            return None
        plus = self.target.find("+")
        return token[:plus] + "+" + token[plus:]


def match_case(token, target):
    if token.isupper() and len(token) > 1:
        return target.upper()
    if token[:1].isupper() and target[:1].islower():
        return target[:1].upper() + target[1:]
    return target


def build_rules(entries):
    words, phrases, homographs = {}, [], {}
    for e in entries:  # later entries override earlier ones
        if e.spelling_only:
            continue
        if e.homograph:
            homographs[e.term.lower()] = e
            continue
        t, s = e.term.split(), e.say.split()
        if len(t) == len(s):
            for a, b in zip(t, s):
                if strip_marks(b) != b or a.lower() != b.lower():
                    words[a.lower()] = Rule(a, b, e)
        else:
            phrases.append(Rule(e.term, e.say, e))
    return words, phrases, homographs


def find_homograph(low, homographs):
    """Homograph entry for a word or one of its case forms."""
    if low in homographs:
        return homographs[low]
    for base, e in homographs.items():
        stems = [base[:-1] if base[-1] in STEM_DROP else base]
        if len(base) > 3 and base[-2] in "оеє" and base[-1] not in STEM_DROP:
            stems.append(base[:-2] + base[-1])  # fleeting vowel: замок -> замку
        for stem in stems:
            if len(stem) >= 3 and low.startswith(stem) and low[len(stem):] in ENDINGS:
                return e
    return None


def apply(text, entries):
    words, phrases, homographs = build_rules(entries)
    report = {"exact": {}, "inflected": {}, "homograph": [], "kept": {}}

    def do_phrases(seg):
        for r in phrases:
            pat = re.compile(r"(?<![\w+])" + re.escape(r.entry.term) + r"(?![\w+])", re.I)
            seg, n = pat.subn(lambda m: match_case(m.group(0), r.target), seg)
            if n:
                report["exact"][r.entry.term] = report["exact"].get(r.entry.term, 0) + n
        return seg

    def do_word(m, seg_line):
        tok = m.group(0)
        if "+" in tok:
            low = strip_marks(tok).lower()
            if low in words:
                report["kept"][tok] = report["kept"].get(tok, 0) + 1
            return tok
        low = tok.lower()
        h = find_homograph(low, homographs)
        if h:
            report["homograph"].append((tok, h, seg_line.strip()))
            return tok
        r = words.get(low)
        if r:
            report["exact"][r.entry.term] = report["exact"].get(r.entry.term, 0) + 1
            return match_case(tok, r.target)
        for r in words.values():
            res = r.inflect(tok)
            if res:
                report["inflected"].setdefault(r.entry.term, set()).add(res)
                return res
        return tok

    out_lines = []
    for line in text.split("\n"):
        parts, pos = [], 0
        for cue in CUE_RE.finditer(line):
            parts.append((line[pos:cue.start()], True))
            parts.append((cue.group(0), False))
            pos = cue.end()
        parts.append((line[pos:], True))
        new = []
        for seg, is_text in parts:
            if is_text:
                seg = do_phrases(seg)
                seg = WORD_RE.sub(lambda m: do_word(m, line), seg)
            new.append(seg)
        out_lines.append("".join(new))
    return "\n".join(out_lines), report


def format_report(report):
    out = []
    if report["exact"]:
        out.append("Застосовано зі словника:")
        out += [f"  {t} — {n}×" for t, n in sorted(report["exact"].items())]
    if report["inflected"]:
        out.append("Відмінкові форми (перевір наголос):")
        out += [f"  {t}: {', '.join(sorted(v))}" for t, v in sorted(report["inflected"].items())]
    if report["homograph"]:
        out.append("Омографи — виріши за контекстом і постав «+» вручну:")
        for tok, e, ctx in report["homograph"]:
            out.append(f"  «{tok}» ({e.note}) — {ctx[:120]}")
    if report["kept"]:
        out.append("Уже мали наголос у тексті, не чіпав:")
        out += [f"  {t} — {n}×" for t, n in sorted(report["kept"].items())]
    if not out:
        out.append("Жодного слова зі словника в тексті не знайдено.")
    return "\n".join(out) + "\n"


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("dicts", nargs="+")
    a = sub.add_parser("apply")
    a.add_argument("dicts", nargs="+")
    a.add_argument("--in", dest="inp")
    a.add_argument("--out")
    a.add_argument("--report")
    r = sub.add_parser("rows")
    r.add_argument("dicts", nargs="+")
    r.add_argument("--out")
    args = p.parse_args(argv)

    entries = []
    for d in args.dicts:
        entries += read_dictionary(d)[1]

    if args.cmd == "check":
        problems = check(entries)
        print(f"Записів: {len(entries)}")
        for pr in problems:
            print(pr)
        print("OK" if not problems else f"Проблем: {len(problems)}")
        return 1 if problems else 0

    if args.cmd == "rows":
        data = json.dumps(server_rows(entries), ensure_ascii=False, indent=1)
        if args.out:
            with open(args.out, "w", encoding="utf-8") as f:
                f.write(data + "\n")
        else:
            print(data)
        return 0

    text = open(args.inp, encoding="utf-8").read() if args.inp else sys.stdin.read()
    result, report = apply(text, entries)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(result)
    else:
        sys.stdout.write(result)
    rep = format_report(report)
    if args.report:
        with open(args.report, "w", encoding="utf-8") as f:
            f.write(rep)
    else:
        sys.stderr.write(rep)
    return 0


if __name__ == "__main__":
    sys.exit(main())
