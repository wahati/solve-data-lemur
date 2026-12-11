#!/usr/bin/env python3
# ============================================================
# 檔案：check-problem-format.py
# 功能：PostToolUse hook（matcher: Write|Edit|MultiEdit）。Claude 寫入 <problem_name>/problem.md 之後，
#       檢查「含中文的行」的標點排版：半形 , : ; 後面如果緊接非空白字元，就回傳 block，要求 Claude 修正。
#       目的：避免中文翻譯寫成「…bottlenecks,需要…」這種擠在一起的格式，統一成「…bottlenecks, 需要…」。
#
# 檢查範圍：
#   - 只看路徑為 <專案>/<題目>/problem.md 的檔案；只看含中文字的行。
#   - 略過：table 的資料列（以 | 開頭）、``` 程式碼區塊、行內 `code`、URL、markdown 連結的網址、
#           數字之間的冒號（00:00:00 這類時間）。
#   - 行尾的標點（後面沒有字元）不算違規。
# 其他標點（全形 ，：；、。）不在檢查範圍。要改規則改 PUNCT。
# 安全：任何例外一律 exit 0，hook 壞掉不能卡住 Claude。
# 手動試跑：echo '{"tool_input":{"file_path":"/abs/path/problem.md"}}' | python3 check-problem-format.py
#           或：python3 check-problem-format.py --scan <file>   （直接掃描並列出，不看 stdin）
# ============================================================
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from problem_filters import find_promo_lines  # noqa: E402

CJK = re.compile(r"[一-鿿]")
PUNCT = re.compile(r"[,:;](?=\S)")  # 半形標點後面緊接非空白字元
INLINE_CODE = re.compile(r"`[^`]*`")
URL = re.compile(r"https?://\S+")
LINK_TARGET = re.compile(r"\]\([^)]*\)")
TIME_LIKE = re.compile(r"(?<=\d):(?=\d)")


def violations(text):
    found, in_fence = [], False
    for no, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or line.lstrip().startswith("|") or not CJK.search(line):
            continue
        scrub = LINK_TARGET.sub("]()", line)
        scrub = INLINE_CODE.sub("``", scrub)
        scrub = URL.sub("", scrub)
        scrub = TIME_LIKE.sub("", scrub)
        for m in PUNCT.finditer(scrub):
            ctx = scrub[max(0, m.start() - 8): m.end() + 8]
            found.append((no, m.group(), ctx))
    return found


def is_problem_md(path, project_dir):
    path = os.path.abspath(path)
    rel = os.path.relpath(path, project_dir)
    parts = rel.split(os.sep)
    return len(parts) == 2 and parts[1] == "problem.md" and not parts[0].startswith(".")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--scan":
        text = open(sys.argv[2], encoding="utf-8").read()
        for no, p, ctx in violations(text):
            print("line {}: '{}' 後面沒有空格：…{}…".format(no, p, ctx))
        for no, snippet in find_promo_lines(text):
            print("line {}: 書籍推銷內容：{}…".format(no, snippet))
        return
    data = json.load(sys.stdin)
    path = (data.get("tool_input") or {}).get("file_path")
    project_dir = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()
    if not path or not os.path.isfile(path) or not is_problem_md(path, project_dir):
        return
    with open(path, encoding="utf-8") as f:
        text = f.read()
    found, promo = violations(text), find_promo_lines(text)
    if not found and not promo:
        return
    rel = os.path.relpath(path, project_dir)
    parts = []
    if found:
        shown = "；".join("第 {} 行 '{}'（…{}…）".format(no, p, ctx) for no, p, ctx in found[:10])
        more = "" if len(found) <= 10 else "（共 {} 處，只列前 10 處）".format(len(found))
        parts.append("中文翻譯排版不合格：半形 , : ; 後面要加一個空格（例如「bottlenecks, 需要」）。違規處：{}{}".format(shown, more))
    if promo:
        parts.append("含不需要的雜訊內容（書籍推銷、Effective ... updated 之類的更新註記）：{}。只刪那一句或那一段（含其中文翻譯），保留其餘題目內容".format(
            "；".join("第 {} 行「{}…」".format(no, snippet) for no, snippet in promo[:5])))
    reason = "[check-problem-format hook] {}：{}。請用 Edit 修正後再繼續。".format(rel, "。另外，".join(parts))
    print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # hook 壞掉不能卡住 Claude
        print(f"check-problem-format: {exc}", file=sys.stderr)
    sys.exit(0)
