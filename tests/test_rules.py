"""Each rule fires on its case and stays quiet on human samples.

    python tests/test_rules.py      (no dependencies)
    python -m pytest -q             (if pytest is installed)
"""
from __future__ import annotations

import ast
import io
import json
import sys
import tempfile
import time
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from korean_ai_tell import BLOCK, WARN, check, lang_of, load_baseline, rules  # noqa: E402
from korean_ai_tell.cli import main  # noqa: E402


def ids(text, lang=None, channel=None, baseline=None):
    return {f.rule_id for f in check(text, lang, channel, baseline)}


# ---------------------------------------------------------------- Korean, grade A
KO_FIRE = [
    ("이번 글에서는 크롤링에 대해 알아보겠습니다.", "ko-guide-intro"),
    ("좋은 질문이에요! 바로 정리해 드릴게요.", "ko-reaction"),
    ("자료 보내 드렸어요. 더 궁금한 점 있으시면 말씀해 주세요.", "ko-leftover"),
    ("제가 아는 한 그 기능은 유료입니다.", "ko-disclaimer"),
    ("안녕하세요, [이름]님.", "ko-placeholder"),
    ("데이터 정제가 이 작업의 핵심입니다.", "ko-inflate"),
    ("혁신적인 자동화 서비스를 소개합니다.", "ko-promo"),
    ("이 결과는 시장의 변화를 보여줍니다.", "ko-commentary"),
    ("단순히 코드가 아니라 경험을 팝니다.", "ko-negation-pair"),
    ("목록입니다.\n첫째, 빠릅니다.", "ko-ordinal"),
    ("가격은 3만 원 — 수정 2회 포함입니다.", "ko-dash"),
    ("작업은 금요일 - 늦어도 토요일 끝납니다.", "ko-dash"),
    ("연구에 따르면 이 방식이 더 빠릅니다.", "ko-unsourced"),
    ("당신의 시간을 아껴 드립니다.", "ko-you"),
    ("당신을 응원합니다.", "ko-you"),
    ("오늘의 주인공은 바로 당신", "ko-you"),
    ("바로당신의 이야기", "ko-you"),  # written without the space
    ("본문입니다.\n## 마무리하며\n", "ko-section-title"),
    ("확인하는 것이 중요합니다. 기록하는 것이 중요합니다. 공유하는 것이 중요합니다.", "ko-must-repeat"),
    # prose right after a link is still prose
    ("[자료](https://example.org)핵심입니다.", "ko-inflate"),
    ("[하나](https://a.example)와[둘](https://b.example)핵심입니다.", "ko-inflate"),
    ("[자료](https://example.org)핵심입니다.\n\n내일 봬요 (오후)", "ko-inflate"),
    ("자료(https://example.org/a_(b))는 업무의 핵심입니다.", "ko-inflate"),
    ("요금[1](혁신적인 서비스 기준)은 그대로예요.", "ko-promo"),  # words in brackets, not an address
    ("[혁신적인 서비스 보러 가기](https://example.org)", "ko-promo"),  # the text of a web link, also on its own line
    ("![혁신적인 서비스](https://example.org/a.png)", "ko-promo"),
    ("데이터 정제가 이 작업의 <b>핵심</b>입니다.", "ko-inflate"),
    # tildes that are not a code fence
    ("반가워요~~~ 물론이죠! 내일 봬요~~~", "ko-reaction"),
    ("~~~ 안녕하세요 ~~~\n물론이죠!\n~~~ 감사합니다 ~~~", "ko-reaction"),
    ("~~~~~~~~~~~~\n물론이죠!\n~~~~~~~~~~~~", "ko-reaction"),
    ("~~~\n물론이죠!", "ko-reaction"),
    # between two blocks, however the first one ends
    ("~~~\n코드\n~~~\n물론이죠!\n~~~\n코드\n~~~", "ko-reaction"),
    ("~~~\n코드\n~~~~\n물론이죠!\n~~~\n코드\n~~~", "ko-reaction"),
    ("~~~\n코드\n  ~~~\n물론이죠!\n~~~\n코드\n~~~", "ko-reaction"),
    ("  ~~~\n  코드\n~~~\n물론이죠!\n~~~\n코드\n~~~", "ko-reaction"),
    ("- ~~~\n  코드\n  ~~~\n\n물론이죠!\n\n~~~\n코드\n~~~", "ko-reaction"),
    ("```\n~~~\n```\n물론이죠!\n```\n~~~\n```", "ko-reaction"),
    # a table ends at the first line that is not a row
    ("인사 | 대답\n--- | ---\n질문 | 답\n\n물론이죠!", "ko-reaction"),
    ("인사 | 대답\n--- | ---\n질문 | 답\n물론이죠!", "ko-reaction"),
    ("인사 | 대답\n--- | ---\n질문 | 답\n---\n물론이죠!", "ko-reaction"),
    ("인사 | 대답\n--- | ---\n질문 | 답\n- 물론이죠! A | B 중에 골라 주세요.", "ko-reaction"),
    ("인사 | 대답\n--- | ---\n질문 | 답\n## 마무리하며", "ko-section-title"),
    ("| 인사 | 대답 |\n|---|---|\n| 질문 | 답 |\n물론이죠!", "ko-reaction"),
    ("| 인사 | 대답 |\n|---|---|\n| 질문 | 답 |\n---\n물론이죠!", "ko-reaction"),
    ("| 인사 | 대답 |\n|---|---|\n| 질문 | 답 |\n</details>\n물론이죠!", "ko-reaction"),
    ("| 인사 | 대답 |\n|---|---|\n| 질문 | 답 |\n물론이죠! A | B 중에 골라 주세요.", "ko-reaction"),
    ("> | 인사 | 대답 |\n> |---|---|\n> | 질문 | 답 |\n물론이죠!", "ko-reaction"),
    # and starts after an empty line
    ("물론이죠!\n인사 | 대답\n--- | ---\n질문 | 답", "ko-reaction"),
    ("- 목록\n물론이죠 | 네\n:-- | --:\n가 | 나", "ko-reaction"),
    ("물론이죠! A | B 중에 골라 주세요.\n---\n끝이에요.", "ko-reaction"),
    # code or a table with a ) in it below a line that starts with a web link
    ("[문서](https://example.org)\n\n~~~\nprint(x)\n~~~\n\n물론이죠! (자료)", "ko-reaction"),
    ("[문서](https://example.org)\n\n이름 | 호출\n--- | ---\n실행 | f(x)\n\n물론이죠! (자료)", "ko-reaction"),
    ("[문서](https://example.org)\n\n``f(x)``를 써요.\n\n물론이죠! (자료)", "ko-reaction"),
    ("[혁신적인 서비스](a.md) ``코드``", "ko-promo"),  # not a line that is only a link
    ("``코드`` [혁신적인 서비스](a.md)", "ko-promo"),
]
KO_CLUSTER = {  # grade B: one sentence per rule
    "ko-eseo": "업무에 있어서 정리가 필요해요.",
    "ko-through": "AI를 통해 줄였어요.",
    "ko-passive": "다음 달에 끝날 것으로 보입니다.",
    "ko-summary": "결론적으로 빨라졌어요.",
    "ko-connective": "또한 가격도 내렸어요.",
    "ko-geot": "주말에도 받는 것이 가능합니다.",
    "ko-over-polite": "일정을 안내드립니다.",
    "ko-fake-range": "기초부터 심화까지 다뤄요.",
    "ko-lecture": "비용은 간과해서는 안 되는 부분이에요.",
}
KO_QUIET = [
    "안녕하세요, 요청하신 데이터 정리는 금요일까지 드릴 수 있어요. 파일 형식만 알려 주시면 맞춰서 보낼게요.",
    "할 일:\n- 데이터 받기\n- 정리해서 보내기",  # a markdown bullet is not a dash separator
    "확인하는 것이 중요합니다. 나머지는 금요일에 보낼게요.",  # one "must" is fine
    "코드는 `a - b`로 계산해요.",  # code is not prose
    "~~~\n물론이죠\n~~~\n위는 예시 코드예요.",
    "~~~ python\n물론이죠\n\n좋은 질문\n~~~\n위는 예시 코드예요.",
    "~~~\n물론이죠\n~~~~",
    "~~~\n```\n물론이죠\n~~~\n위는 예시 코드예요.",
    "~~~\n``물론이죠``\n~~~\n위는 예시 코드예요.",
    "```\n~~~\n물론이죠\n```\n위는 예시 코드예요.",
    "````\n물론이죠\n```\n위는 예시 코드예요.",  # closed by a shorter fence
    "- ~~~\n  코드\n  ~~~\n\n```\n물론이죠\n```\n위는 예시 코드예요.",
    "인사 | 대답\n--- | ---\n질문 | 물론이죠",  # a table without outer pipes
    "표예요.\n\n인사 | 대답\n:-- | --:\n질문 | 답\n감사 | 물론이죠\n\n끝이에요.",
    "~~~\n코드\n~~~\n\n인사 | 대답\n|---|---|\n질문 | 물론이죠",
    "| 인사 | 대답 |\n|---|---|\n| 질문 | 물론이죠 |",
    "[자료](https://example.org/핵심입니다)에 있어요.",
    "해당신청서는 금요일까지 보내 주세요.",  # not the pronoun
    "당신청서는 금요일까지 보내 주세요.",
    "마을에서는 성황당신을 모셔요.",
    "당신규사업은 내년에 시작해요.",
]


def test_korean_rules_fire():
    for text, rid in KO_FIRE:
        got = ids(text, "ko")
        assert rid in got, (rid, text, got)
        assert all(f.severity == BLOCK for f in check(text, "ko") if f.rule_id == rid)


def test_korean_human_samples_stay_quiet():
    for text in KO_QUIET + [t.replace("\n", "\r\n") for t in KO_QUIET]:
        assert ids(text, "ko") == set(), (text, ids(text, "ko"))


def test_korean_feel_good_warns_once():
    for text in ("고객 만족도 향상에 기여해요.", "주민 체감도 높은 서비스예요.", "삶의 질 제고가 목표예요.",
                 # a figure in the next sentence is about something else, however the first one ends
                 "만족도 향상을 추진합니다! 2차 사업은 별개입니다.", "만족도 향상이 될까요? 3월에 봐요.",
                 "삶의 질 제고\n\n```\nprint(1)\n```\n\n2차 사업은 별개예요."):
        got = check(text, "ko")
        assert [(f.severity, f.rule_id) for f in got] == [(WARN, "ko-feel-good")], (text, got)
    for text in ("만족도 조사 결과를 정리했어요.", "만족도 향상 폭은 12%예요.", "만족도 향상(72점에서 85점)을 확인했어요.",
                 "만족도 향상 폭은 12%예요!",
                 "체감온도 높은 날이에요.", "\"만족도 향상\"이라는 말은 뺐어요.", "‘만족도 향상’이라는 말은 뺐어요."):
        assert ids(text, "ko") == set(), (text, ids(text, "ko"))


def test_korean_grade_b_needs_a_cluster():
    rids = list(KO_CLUSTER)
    for i in range(len(rids)):
        three = [rids[i], rids[i - 1], rids[i - 2]]
        two = " ".join(KO_CLUSTER[r] for r in three[:2])
        assert ids(two, "ko") == set(), (two, ids(two, "ko"))
        got = check(two + " " + KO_CLUSTER[three[2]], "ko")
        assert {f.rule_id for f in got} == set(three), got
        assert all(f.severity == WARN for f in got)


# ---------------------------------------------------------------- English
EN_FIRE = [
    ("Heads up, the run finished.", "ai-opener"),
    ("The pipeline uses one prompt — the reader gets two.", "emdash"),
    ("Moreover, we leverage the planner for this.", "formal-connector"),
    ("Moreover, we leverage the planner for this.", "llm-vocab"),
    ("You're right, the count was off by one.", "agreement-opener"),
    ("First, the planner. Second, the builder.", "ordinal"),
    ("the planner output → the builder input.", "arrow"),
    ("the planner reads the request and then the builder takes the plan and then the "
     "refiner looks at the result and then the scorer compares it with the ground truth "
     "and then the report writer puts all of it in one table for the team to read.", "runon"),
    ("Understood. The reading branch finished overnight.", "spoken-opener"),
    ("Three things changed since last week. First the parser.", "count-announce"),
    ("Short answer to your question. We already have one.", "stock-frame"),
    ("So the first one is the parser, the second one is the ranker.", "stock-frame"),
    ("Sounds good, let me know when it's merged.", "avoid-phrase"),
    ("Hi Sam, thanks, noted. I'll remove it by the 9th.", "ack-filler"),
    ("Noted! I'll send it tomorrow.", "ack-filler"),
    ("It is not only fast but cheap.", "not-only"),
    ("Feel free to edit the table.", "pleasantry"),
    ("The run failed twice. The lesson is to pin the version.", "moral-closer"),
    ("I just really like it.", "filler"),
    ("Maybe it is kind of slow.", "hedge-stack"),
    ("[Leverage our seamless platform](https://example.org)", "llm-vocab"),
    ("``Leverage it'' he said, and ``use it'' she said.", "llm-vocab"),  # quotation marks, not code
    ("`a` we leverage it ``b``", "llm-vocab"),
]
EN_QUIET = [
    "the branch is pushed. i ran 12 of the 40 parts, 9 built.",
    "sounds good, i'll take the second ticket",  # social assent, not technical
    "TLDR: the run is green.",
    "```\nx — y\n```\nthe fence is code, the prose is clean.",
    "the column is called ``leverage`` in the file.",
    "the page is https://example.org/a_(leverage) now.",
    "the page is https://example.org/?filter[leverage]=1 now.",
    "the page is https://example.org/what's-pivotal now.",
    "``leverage`` and ``pivotal`` are columns.",
    "the robust check passed on all 12 parts.",
    # an address leaves nothing behind that reads as an arrow
    "<!-- the numbers for all of the parts are in [the plan](https://example.org)-->\nthe parser is done.",
    '<img alt="The dashboard after the last change" width=600 src=https://example.org/plan.png>',
    "As noted above, the run failed twice.",
    "So the answer was short. Yeah.",
]


def test_english_rules_fire():
    for text, rid in EN_FIRE:
        assert rid in ids(text, "en"), (rid, text, ids(text, "en"))


def test_english_human_samples_stay_quiet():
    for text in EN_QUIET:
        assert ids(text, "en") == set(), (text, ids(text, "en"))


HALF = " ".join(["word"] * 21)


def test_a_block_or_a_link_line_leaves_the_sentences_around_it_alone():
    image, link = "![The evaluation dashboard after the change](cover.png)", "[The report](report.md)"
    code, table = "~~~\n# build\nmake all\n~~~", "part | value\n--- | ---\na | 1.5"
    for block in (image, link, "[The long\nreport](report.md)", code, table, "```\nx = 1\n```",
                  "| a | b |\n|---|---|\n| 1 | 2 |"):
        for first, rid in [("Three things changed since last week.", "count-announce"),
                           ("Understood. It runs.", "spoken-opener"),
                           ("You're right, the count was off by one.", "agreement-opener")]:
            assert rid in ids(f"{block}\n\n{first}", "en"), (block, first)  # the first sentence is still the first
        # two sentences do not become one
        assert ids(f"{HALF}.\n\n{block}\n\n{HALF}.", "en") == set(), block
        chat = "The parser reads every dimension on the sheet. " * 12  # 96 words, no short sentence
        got = {(f.rule_id, f.match) for f in check(f"{chat}\n\n{block}", "en", "chat")}
        assert got == {("no-short-sentence", "12 sentences"), ("length", "96 words")}, (block, got)
    ends = "part | value\n:-- | --:\na | It runs."
    for block in (code, table, ends, f"{link}\n\n{code}\n\n{image}"):  # not after a colon either
        assert ids(f"{HALF}:\n\n{block}\n\n{HALF}.", "en") == set(), block
    for line in (image, link, "[The report](https://example.org)", "~~~\nmake all\n~~~", "``-v``",
                 "```\n# build\nIt runs. It stops.\n```"):  # and one is not cut in two
        assert "runon" in ids(f"{HALF}\n{line}\n{HALF}", "en"), line
    assert "agreement-opener" in ids("```\n" + "x = 1\n" * 9 + "```\nYou're right, it was off by one.", "en")


def test_each_rule_reports_its_first_match():
    for text, rid, match in [("Maybe perhaps. I think maybe.", "hedge-stack", "Maybe perhaps."),
                             ("I hope this helps. Let me know.", "avoid-phrase", "I hope this helps"),
                             (" ".join(["one"] * 39) + ". " + " ".join(["two"] * 39) + ".", "runon",
                              " ".join(["one"] * 9) + "...")]:
        got = [f.match for f in check(text, "en") if f.rule_id == rid]
        assert got == [match], (rid, got)


def test_the_line_is_never_a_line_above_the_match():
    cases = ([(text, "ko") for text, _ in KO_FIRE] + [(text, "en") for text, _ in EN_FIRE]
             + [(e["test_positive"], "ko") for e in rules.LEXICON["entries"]])
    for text, lang in cases:
        for f in check("Fine.\n\n" + text, lang):
            assert f.line >= 3 and not f.match.startswith("."), (text, f)
    for text, lang, rid in [("Thanks,\nnoted. Bye.", "en", "ack-filler"), (">\nSummary: it runs.", "en", "ai-opener"),
                            (">\nFirst, the planner.", "en", "ordinal"), ("#\n마무리하며\n", "ko", "ko-section-title")]:
        assert [f.line for f in check(text, lang) if f.rule_id == rid] == [2], (text, check(text, lang))


def test_plain_spoken_style_stays_quiet():
    spoken = "So I worked on the reading part. Yeah, mostly the dimensions. It took a while. I think it's stable now."
    assert ids(spoken, "en", "speech") == set(), ids(spoken, "en", "speech")


# ---------------------------------------------------------------- channels and baseline
LONG = " ".join(["The parser now reads every dimension on the sheet and checks it against the view."] * 6)
LETTER = " ".join(["I built an evaluation that caught a silent regression before release."] * 30)


def test_channels():
    assert "length" in ids(LONG, "en", "speech")
    assert "no-short-sentence" in ids(LONG, "en", "speech")
    assert "length" not in ids(LETTER, "en", "letter")
    assert "length" in ids(LETTER, "en", "chat")
    assert "length" not in ids(LONG, "en")  # no channel, no length check
    assert "length" in ids(LISTING, "ko", "listing")
    links = "하나 [둘](https://example.org) [셋](./a.md) 넷(https://example.org) https://example.org"
    counted = check(links, "ko", "x", {"channels": {"x": {"cap": 3}}})
    assert [f.match for f in counted] == ["4 words"]  # an address is not a word


LISTING = "\n".join(f"{i}번째 줄이에요." for i in range(12))


def _rule_ids():
    """Every id the checker can report: the rule tables, plus the ids written straight into a Finding(...) call."""
    calls = [n for n in ast.walk(ast.parse(Path(rules.__file__).read_text(encoding="utf-8")))
             if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "Finding"]
    return ({c.args[1].value for c in calls if isinstance(c.args[1], ast.Constant)}
            | {row[0] for table in (rules.KO_A, rules.KO_B, rules.KO_LEX, rules.EN_RULES) for row in table})


def test_every_rule_fires_with_a_match_and_a_hint():
    cases = ([(text, "ko", None) for text, _ in KO_FIRE] + [(text, "en", None) for text, _ in EN_FIRE]
             + [(e["test_positive"], "ko", None) for e in rules.LEXICON["entries"]]
             + [(" ".join(KO_CLUSTER.values()), "ko", None), (LONG, "en", "speech"), (LISTING, "ko", "listing"),
                ("고객 만족도 향상에 기여해요.", "ko", None)])
    found = [f for case in cases for f in check(*case)]
    assert _rule_ids() == {f.rule_id for f in found}, _rule_ids() ^ {f.rule_id for f in found}
    for f in found:
        assert f.match and f.hint, f


def test_baseline_file_overrides_defaults():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "baseline.json"
        p.write_text(json.dumps({"_note": "x", "avoid_phrases": ["circle back"]}), encoding="utf-8")
        b = load_baseline(p)
        assert "avoid-phrase" in ids("Let's circle back on Monday.", "en", None, b)
        assert "avoid-phrase" not in ids("Sounds good, let me know.", "en", None, b)
        assert "chat" in b["channels"]  # keys the file leaves out keep their defaults


def test_baseline_file_changes_only_the_limits_it_names():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "baseline.json"
        p.write_text(json.dumps({"channels": {"chat": {"cap": 70}, "letter": {"min": None},
                                              "listing": {"lines": None, "cap": 20}, "sms": {"cap": 5}}}),
                     encoding="utf-8")
        b = load_baseline(p)
    words = {n: " ".join(["가"] * n) for n in (6, 65, 71, 101)}
    assert check("Hi.", "en", "email", b) == []  # a channel the file does not name
    assert [f.severity for f in check(words[65], "ko", "chat", b)] == []
    assert [f.severity for f in check(words[71], "ko", "chat", b)] == [WARN]
    assert [f.severity for f in check(words[101], "ko", "chat", b)] == [BLOCK]  # the default hard limit still holds
    assert check(words[6], "ko", "letter", b) == []  # null turns a limit off
    assert [f.match for f in check(LISTING, "ko", "listing", b)] == ["24 words"]
    assert [f.severity for f in check(words[6], "ko", "sms", b)] == [WARN]
    assert load_baseline(None)["channels"]["chat"]["cap"] == 60  # the defaults themselves are untouched


def test_each_limit_of_a_channel_is_checked():
    def length(channel, limits, words, lines=1):
        text = "\n".join([" ".join(["가"] * (words // lines))] * lines)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "baseline.json"
            p.write_text(json.dumps({"channels": {channel: limits}}), encoding="utf-8")
            return [(f.severity, f.match) for f in check(text, "ko", channel, load_baseline(p))]
    assert length("listing", {"cap": 20, "hard": 40}, 120, 12) == [(BLOCK, "120 words")]  # and over 10 lines
    assert length("listing", {"cap": 200, "hard": 400}, 120, 12) == [(WARN, "12 lines")]
    assert length("chat", {"cap": 120}, 110) == [(BLOCK, "110 words")]  # the default hard limit is 100
    assert length("chat", {"cap": None}, 100) == []
    assert length("chat", {"cap": None}, 101) == [(BLOCK, "101 words")]
    assert length("chat", {"hard": None}, 101) == [(WARN, "101 words")]
    assert length("chat", None, 101) == []  # null for the channel: none of its limits
    assert length("letter", {}, 249) == [(WARN, "249 words")] and length("letter", {}, 250) == []


def test_null_turns_a_baseline_key_off():
    text = "So let me know when the run is over please. " * 20
    assert {"avoid-phrase", "no-short-sentence", "length"} <= ids(text, "en", "chat")
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "baseline.json"
        for key, rid in [("channels", "length"), ("avoid_phrases", "avoid-phrase"),
                         ("short_sentence_words", "no-short-sentence")]:
            p.write_text(json.dumps({key: None}), encoding="utf-8")
            assert ids(text, "en", "chat", load_baseline(p)) == ids(text, "en", "chat") - {rid}, key


def test_example_baseline_loads():
    b = load_baseline(Path(__file__).resolve().parents[1] / "baseline.example.json")
    assert b["channels"]["chat"]["cap"] > 0 and b["avoid_phrases"]


# ---------------------------------------------------------------- language detection
def test_lang_of():
    assert lang_of("Rechecked the reply above against the files and found nothing to correct.") == "en"
    mixed = ("실행기를 `py -3`로 바꿨고 `hooks/dispatch.py`가 `hook_registry.json`을 읽어 PreToolUse 훅 11개를 "
             "한 번에 돌립니다. 결과는 https://github.com/example/repo 에 push했습니다. "
             "Stop 게이트·MCP·LoRA·RAG 같은 이름은 그대로 둡니다.")
    assert lang_of(mixed) == "ko"
    assert lang_of("결과입니다.\n\n```\nTraceback (most recent call last): File \"x.py\", line 3\n```") == "ko"


# ---------------------------------------------------------------- CLI
def _run(*argv):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = main(list(argv))
    return code, buf.getvalue()


def test_cli_exit_codes():
    with tempfile.TemporaryDirectory() as d:
        bad, good = Path(d) / "bad.md", Path(d) / "good.md"
        bad.write_text("안녕하세요.\n자료 보내 드렸어요. 더 궁금한 점 있으시면 말씀해 주세요.\n", encoding="utf-8")
        good.write_text(KO_QUIET[0], encoding="utf-8")
        code, out = _run(str(bad))
        assert code == 1 and "ko-leftover" in out and "bad.md:2:" in out, out
        code, out = _run(str(good))
        assert code == 0 and "0 finding(s)" in out, out


def test_cli_line_is_the_line_of_the_match():
    cases = [
        ("문장.\n저장해야 합니다. 검사해야 합니다. 확인해야 합니다.\n", "ko-must-repeat", 2),
        ("목록입니다.\n\n첫째, 빠릅니다.\n", "ko-ordinal", 3),
        ("데이터 정제가\n이 작업의 **핵심**입니다.\n", "ko-inflate", 2),  # markers inside the match
        ("```\n물론이죠\n```\n물론이죠!\n", "ko-reaction", 4),  # the same words in code come first
        ("| 가 | 나 |\n|---|---|\n| 다 | 라 |\n\n물론이죠!\n", "ko-reaction", 5),
        ("| 혼자 있는 줄 |\n물론이죠!\n", "ko-reaction", 2),
        ("~~~\n가\n~~~\n\n나 | 다\n--- | ---\n라 | 마\n\n![바](a.png)\n\n`사\n물론이죠!\n", "ko-reaction", 12),
        ("도입은 끝났다.\n팀의 잠재력을 잠금 해제한다.\n", "ko-lex-AST-01", 2),
        ("Clean.\nI just really like it.\n", "filler", 2),
        ("Clean.\nMaybe it is kind of slow.\n", "hedge-stack", 2),
        ("Clean.\n" + " ".join(["word"] * 39) + ".\n", "runon", 2),
        ("\nUnderstood. It runs.\n", "spoken-opener", 2),
        ("Clean.\nSo let me know.\n", "avoid-phrase", 2),
    ]
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "x.md"
        for text, rid, line in cases:
            p.write_text(text, encoding="utf-8")
            out = _run(str(p))[1]
            assert any(f"x.md:{line}: " in row and f" {rid} " in row for row in out.splitlines()), (rid, line, out)


def test_cli_shows_control_characters_instead_of_sending_them():
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "x.md"
        p.write_text("Maybe perhaps \x1b[31mred\x1b[0m.", encoding="utf-8")
        out = _run(str(p))[1]
    assert "\x1b" not in out and "\\x1b[31mred" in out, repr(out)


def test_examples_before_and_after():
    ex = Path(__file__).resolve().parents[1] / "examples"
    assert _run(str(ex / "before.md"))[0] == 1
    assert _run(str(ex / "after.md")) == (0, f"{ex / 'after.md'}: lang=ko 0 finding(s)\n")


def test_lexicon_entries_fire_on_their_own_examples():
    from korean_ai_tell.rules import LEXICON
    assert len(LEXICON["entries"]) == 133, len(LEXICON["entries"])
    for e in LEXICON["entries"]:
        rid = f"ko-lex-{e['id']}"
        assert rid in ids(e["test_positive"], "ko"), (rid, e["test_positive"])
        # the negative example is also the rewrite the hint suggests: it may not trade the warning for a BLOCK
        assert e["test_negative"], rid
        got = check(e["test_negative"], "ko")
        assert rid not in {f.rule_id for f in got} and all(f.severity == WARN for f in got), (rid, got)


def test_lexicon_hit_is_a_warning_and_skips_quotes():
    found = [f for f in check("이 교육은 직원의 잠재력을 잠금 해제한다.", "ko") if f.rule_id == "ko-lex-AST-01"]
    assert found and found[0].severity == WARN, found
    near, far = (f"화면{' ' * n}잠금 해제" for n in (10, 11))  # an exclusion word counts within 12 characters
    assert "ko-lex-AST-01" not in ids(near, "ko") and "ko-lex-AST-01" in ids(far, "ko")
    for quoted in ('"잠재력을 잠금 해제한다"', "“잠재력을 잠금 해제한다”", "「잠재력을 잠금 해제한다」", "'잠재력을 잠금 해제한다'",
                   "‘잠재력을 잠금 해제한다’", "('잠재력을 잠금 해제한다')", "'성장'과 '잠금 해제'", '"잠재력을\n잠금 해제한다"'):
        assert "ko-lex-AST-01" not in ids(f"그는 {quoted}라고 썼다.", "ko"), quoted
    for unquoted in (
            "'성장'은 잠재력을 잠금 해제한다. '혁신'도 그렇다.",  # between two quotations
            '"성장"은 어제고\n잠재력을 잠금 해제한다. "혁신"은 내일이다.',
            '그는 "성장이 목표라고 했다.\n잠재력을 잠금 해제한다. "끝"이다.',
            '"성장 "이라고 했고\n잠재력을 잠금 해제한다. 그리고 "혁신"이라고 했다.',
            '"성장이 목표예요.\n\n잠재력을 잠금 해제한다.\n\n끝"',  # a quotation does not run past its paragraph
            '- "성장 목표\n- 잠재력을 잠금 해제한다\n- 끝"',  # or its list item
            '- "성장 목표\n- 잠재력을 잠금 해제한다"',
            '1. "성장 목표\n2. 잠재력을 잠금 해제한다\n3. 끝"',
            '- 24" 모니터\n- 잠재력을 잠금 해제한다\n- 27" 모니터',  # inches and feet
            '24" 모니터\n잠재력을 잠금 해제한다. 27" 모니터',
            "5' 높이에서 잠재력을 잠금 해제한다. 6' 높이예요.",
            "CEOs' 발표는 잠재력을 잠금 해제한다. CTOs' 발표는 내일이에요.",  # apostrophes
            "'24년에는 잠재력을 잠금 해제한다. CEO's 발표는 내일이에요.",
            "'24년 잠금 해제·'25년 확대",
            "'24년에는 잠재력을 잠금 해제한다. 그리고 '성장'을 목표로 해요.",
            "‘24년에는 잠재력을 잠금 해제한다. CEOs’ 발표는 내일이에요.",
            "'24년에는 잠재력을 잠금 해제한다. CEOs' 발표는 내일이에요.",
            "CEO's 발표는 잠재력을 잠금 해제한다. CEOs' 발표는 내일이에요.",
            "'성장을 목표로 잠재력을 잠금 해제한다. '혁신'도 목표다.",  # a mark that is never closed
            "'성장을 목표로 잠재력을 잠금 해제한다. CEO's 발표는 내일이에요.",
            '그는 "성장이 목표라고 했다.\n잠재력을 잠금 해제한다. 책상은 60" 너비다.',
            '"성장 "이라고 했고\n잠재력을 잠금 해제한다. 목표:"혁신"',
            '24"형이\n잠재력을 잠금 해제한다"고 썼다.',
            "'24년에는 잠재력을 잠금 해제한다('성장' 목표)."):
        assert "ko-lex-AST-01" in ids(unquoted, "ko"), unquoted


def test_long_runs_are_not_slow():
    line = "x = 1\n" * 10000
    marks = ("`", "'", '"', ">", "|", "-", "(", "https://(", "- ", "~~~\n", "a | b\n- | -\n", " \n")
    runs = ["~" * 40000, "~~~" + " " * 40000 + "!", "a | b\n- | -" + " " * 40000 + "!"] + [mark * 3000 for mark in marks]
    for text in [f"```\n{line}```\n", f"~~~\n{line}~~~\n", *runs]:
        for lang in ("en", "ko"):
            start = time.process_time()
            check(text, lang)
            assert time.process_time() - start < 5, (lang, text[:12])  # under 1 s each on a busy laptop


if __name__ == "__main__":
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_") and callable(f)]
    failed = 0
    for name, fn in tests:
        try:
            fn()
            print(f"PASS  {name}")
        except AssertionError as e:
            failed += 1
            print(f"FAIL  {name}  {e}")
    print(f"\n{len(tests) - failed}/{len(tests)} passed")
    sys.exit(1 if failed else 0)
