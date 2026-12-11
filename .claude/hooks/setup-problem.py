#!/usr/bin/env python3
# ============================================================
# 檔案：setup-problem.py
# 功能：UserPromptSubmit hook（project 層級）。偵測使用者貼上的 DataLemur Jina markdown，自動做「確定性」的建檔：
#       <problem_name>/problem.md、<problem_name>/<yyyyMMdd>/answer.sql（空）、conversation.md（空）。
#       environment.sql 需要解析 table / 型別 / 日期，交給 Claude 寫並載入；由 check-setup.py（Stop hook）驗收。
#
# 偵測條件：prompt 內同時有 "URL Source: https://datalemur.com/questions/<slug>" 與 "Markdown Content:"。
# <problem_name>：URL 最後一段 slug（本來就不含公司名），去掉開頭的 "sql-"，保留尾端編號（例如 sql-average-post-hiatus-1 → average-post-hiatus-1）。
# 資料夾已存在：不覆蓋任何檔案，只提醒 Claude（由使用者決定是否開新的 review attempt）。
# 與 Stalemate! 無關：建檔照常執行（Stalemate! 只管 conversation.md 的記錄）。
# 狀態：新建的題目記在 ~/.cache/solve-data-lemur-setup-state.json，供 check-setup.py 驗收。
# 安全：任何例外一律 exit 0，不能卡住使用者送出訊息。
# 手動試跑：echo '{"prompt":"...","session_id":"x"}' | CLAUDE_PROJECT_DIR=<dir> python3 setup-problem.py
# ============================================================
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from problem_filters import drop_promo_blocks  # noqa: E402

URL_RE = re.compile(r"URL Source:\s*https://datalemur\.com/questions/([a-z0-9][a-z0-9-]*)")
CONTENT_RE = re.compile(r"Markdown Content:[ \t]*\r?\n")
TAG_RE = re.compile(r"</?pasted_content\b[^>]*>")
STATE_FILE = os.path.expanduser("~/.cache/solve-data-lemur-setup-state.json")


def clean_problem(prompt, slug):
    """只留 'Markdown Content:' 之後的內容；去掉開頭導覽列、含 'SQL Interview Question' 的標題、結尾的分頁標籤。"""
    body = prompt[CONTENT_RE.search(prompt).end():]
    lines = body.splitlines()
    first = next((i for i, l in enumerate(lines) if l.startswith("## ")), 0)
    lines = lines[first:]
    out = []
    for line in lines:
        # 貼上內容外層的 <pasted_content ...> / </pasted_content ...> 標籤不是題目的一部分
        no_tag = TAG_RE.sub("", line)
        if no_tag != line and not no_tag.strip():
            continue
        line = no_tag
        if line.startswith("#") and "SQL Interview Question" in line:
            continue
        if not line.strip() and (not out or not out[-1].strip()):  # 開頭的空行、連續空行都收斂掉
            continue
        out.append(line.rstrip())
    if not out or not out[0].startswith("## "):
        out.insert(0, "## " + slug.replace("-", " ").title())
        out.insert(1, "")
    while out and out[-1].strip() in ("", "Input", "Output"):
        out.pop()
    out, removed = drop_promo_blocks(out)  # 書籍推銷段落（見 problem_filters.py）
    while out and not out[-1].strip():
        out.pop()
    return "\n".join(out) + "\n", removed


def emit(context):
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": context}},
                     ensure_ascii=False))


def main():
    data = json.load(sys.stdin)
    prompt = data.get("prompt") or ""
    m = URL_RE.search(prompt)
    if not m or not CONTENT_RE.search(prompt):
        return
    slug = re.sub(r"^sql-", "", m.group(1)) or m.group(1)  # URL 常見的 sql- 前綴不放進資料夾名稱（保留尾端的 -1 等編號）
    project_dir = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()
    problem_dir = os.path.join(project_dir, slug)

    if os.path.exists(problem_dir):
        emit("[setup-problem hook] 偵測到貼上的新題目，但資料夾 {}/ 已存在，hook 沒有建立或覆蓋任何檔案。"
             "請告訴使用者此題已存在，詢問是否要開新的 review attempt（New Review Attempt 流程）。".format(slug))
        return

    date = datetime.datetime.now().strftime("%Y%m%d")
    attempt_dir = os.path.join(problem_dir, date)
    os.makedirs(attempt_dir)
    text, removed = clean_problem(prompt, slug)
    with open(os.path.join(problem_dir, "problem.md"), "w", encoding="utf-8") as f:
        f.write(text)
    for name in ("answer.sql", "conversation.md"):
        open(os.path.join(attempt_dir, name), "a").close()

    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            state = json.load(f)
    except (OSError, json.JSONDecodeError):
        state = {}
    state[data.get("session_id", "")] = {"problem": slug, "dir": problem_dir, "blocks": 0}
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f)

    emit("[setup-problem hook] 已自動建立 {slug}/problem.md、{slug}/{date}/answer.sql（空）、{slug}/{date}/conversation.md（空）。"
         "還缺的步驟由你完成：(0) 依 .claude/CLAUDE.md「Translate problem.md」的規則，在 {slug}/problem.md 每一段英文敘述下方補上繁體中文翻譯；(1) 依 {slug}/problem.md 的 table schema 與 Example Input，照 .claude/templates/environment.sql "
         "寫 {slug}/environment.sql；(2) 執行 bash .claude/scripts/setup-db.sh {slug}/environment.sql 載入。"
         "{promo}翻譯時不要翻譯書籍推銷與 Effective ... updated 之類的更新註記；若 hook 擋下並指出殘留的行，只刪那一句或那一段（含其中文翻譯），保留其餘題目內容。"
         "這一輪只做建檔，不要檢查答案、不要給 hint。Stop hook 會驗收 environment.sql 與 database，沒完成會擋下。".format(
             slug=slug, date=date,
             promo="problem.md 已自動刪除 {} 段雜訊段落（書籍推銷或更新註記）。".format(removed) if removed else ""))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # hook 壞掉不能卡住使用者
        print(f"setup-problem: {exc}", file=sys.stderr)
    sys.exit(0)
