"""Rebuild korean_ai_tell/lexicon_im_not_ai.json from im-not-ai's word lexicon at a pinned commit.

    python scripts/build_lexicon.py            # writes the file, prints how many entries were kept

Kept: entries whose tier is "change" and that are not skipped for general writing, minus three
that rules.py already covers. Bump SHA on purpose and rerun the tests: a new upstream version is a change.
"""
import json
import sys
import urllib.request
from pathlib import Path

SHA = "09d54e48406fc89de9ab5a1c64510e9c75ce6cf3"  # last commit touching lexicon.json, 2026-12-09
URL = f"https://raw.githubusercontent.com/epoko77-ai/im-not-ai/{SHA}/skills/humanize-korean/references/lexicon.json"
SKIP = {"AST-42", "WEB-077", "WEB-079"}  # already covered by ko-promo, ko-must-repeat and ko-eseo
CHANGED = {  # our edits to upstream entries
    # upstream suggests "좋은 질문이에요", which is itself a ko-reaction BLOCK
    "WEB-110": {"test_negative": "질문하신 기능은 다음 주에 나와요.",
                "how": "삭제: 리액션을 빼고 바로 답부터 쓴다. 예) \"정말 깊은 질문이에요. 다음 주에 나와요.\" → \"다음 주에 나와요.\""},
    # upstream ships no negative example
    "WEB-132": {"test_negative": "입사하면 정산 데이터 검수부터 맡겠습니다."},
}
FIELDS = ("id", "headword", "regex", "regex_exclude", "test_positive", "test_negative")
OUT = Path(__file__).resolve().parents[1] / "korean_ai_tell" / "lexicon_im_not_ai.json"


def main() -> int:
    src = json.load(urllib.request.urlopen(URL, timeout=30))
    keep = [{k: e[k] for k in FIELDS} | {"how": e["how"]["일반"]} | CHANGED.get(e["id"], {})
            for e in src["entries"]
            if e["tier"] == "change" and "일반" not in (e["skip_genres"] or []) and e["id"] not in SKIP]
    meta = {"source": f"epoko77-ai/im-not-ai {SHA} skills/humanize-korean/references/lexicon.json "
                      f"(v{src['meta']['version']})",
            "license": "MIT, Copyright (c) 2026 epoko77-ai",
            "kept": "tier change, not skipped for general writing",
            "changed": "; ".join(f"{i}: {', '.join(edit)}" for i, edit in CHANGED.items())}
    OUT.write_text(json.dumps({"meta": meta, "entries": keep}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(len(keep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
