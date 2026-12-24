"""ai-tell FILE... [--lang ko|en] [--channel NAME] [--baseline FILE]

Prints one line per finding and exits 1 when any finding is BLOCK, so it can run in pre-commit or CI.
Use '-' to read standard input.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .rules import BLOCK, check, lang_of, load_baseline


def _printable(s: str) -> str:
    """Control characters as escapes: the checked file may be someone else's, and a terminal obeys a raw ESC."""
    return "".join(c if c.isprintable() else repr(c)[1:-1] for c in s)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="ai-tell", description="Flag AI tells in Korean (or English) text.")
    ap.add_argument("files", nargs="+", help="text or Markdown files, '-' for stdin")
    ap.add_argument("--lang", choices=["ko", "en"], help="default: detect per file")
    ap.add_argument("--channel", help="length budget to apply (chat, speech, email, linkedin, letter, listing)")
    ap.add_argument("--baseline", help="JSON file that overrides channels, avoid_phrases, short_sentence_words")
    args = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    baseline = load_baseline(args.baseline)
    blocked = False
    for name in args.files:
        text = sys.stdin.read() if name == "-" else Path(name).read_text(encoding="utf-8")
        findings = check(text, args.lang, args.channel, baseline)
        name = _printable(name)
        print(f"{name}: lang={args.lang or lang_of(text)} {len(findings)} finding(s)")
        for f in sorted(findings, key=lambda f: f.line):
            print(f'  {name}:{f.line}: {f.severity:5} {f.rule_id} "{_printable(f.match)}" -> {f.hint}')
        blocked |= any(f.severity == BLOCK for f in findings)
    return 1 if blocked else 0


if __name__ == "__main__":
    sys.exit(main())
