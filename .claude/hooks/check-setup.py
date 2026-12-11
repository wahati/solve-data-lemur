#!/usr/bin/env python3
# ============================================================
# 檔案：check-setup.py
# 功能：Stop hook（project 層級）。驗收 setup-problem.py 建的新題目：
#       (1) <problem_name>/environment.sql 存在，且有 CREATE TABLE 與 INSERT；
#       (2) practice database 的 public schema 已有 environment.sql 裡的每一張 table。
#       沒完成就回傳 block，要求 Claude 補完才能結束這一輪（同一題最多擋 MAX_BLOCKS 次，避免無限迴圈）。
#       完成後清掉該 session 的 pending 狀態。
# 狀態：~/.cache/solve-data-lemur-setup-state.json（由 setup-problem.py 寫入）。
# 安全：任何例外一律 exit 0，hook 壞掉不能卡住 Claude。
# ============================================================
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from problem_filters import find_promo_lines  # noqa: E402

STATE_FILE = os.path.expanduser("~/.cache/solve-data-lemur-setup-state.json")
MAX_BLOCKS = 3
PSQL = ["psql", "-h", "127.0.0.1", "-p", "5433", "-U", "postgres", "-d", "datalemur", "-At", "-c",
        "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"]


def env_problems(slug, env_path):
    if not os.path.isfile(env_path):
        return ["{}/environment.sql 不存在".format(slug)]
    with open(env_path, encoding="utf-8") as f:
        sql = f.read()
    tables = re.findall(r"CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?\"?(\w+)\"?", sql, re.IGNORECASE)
    if not tables or not re.search(r"INSERT\s+INTO", sql, re.IGNORECASE):
        return ["{}/environment.sql 缺少 CREATE TABLE 或 INSERT（還是空的或只有範本）".format(slug)]
    try:
        r = subprocess.run(PSQL, capture_output=True, text=True, timeout=5,
                           env=dict(os.environ, PGPASSWORD="datalemur"))
    except (OSError, subprocess.TimeoutExpired) as exc:
        return ["無法連線 practice database（{}）。請先執行 bash .claude/scripts/setup-db.sh".format(exc)]
    if r.returncode != 0:
        return ["無法連線 practice database：{}".format(r.stderr.strip())]
    loaded = set(r.stdout.split())
    missing = [t for t in tables if t not in loaded]
    if missing:
        return ["practice database 尚未載入 {}（缺 table：{}）".format(env_path.split("/")[-2] + "/environment.sql",
                                                                 ", ".join(missing))]
    return []


def problems(slug, env_path):
    """problem.md 不能殘留書籍推銷內容（setup-problem.py 只刪得掉明確的單行段落）+ environment.sql / database 驗收。"""
    issues = []
    pm = os.path.join(os.path.dirname(env_path), "problem.md")
    if os.path.isfile(pm):
        with open(pm, encoding="utf-8") as f:
            promo = find_promo_lines(f.read())
        if promo:
            issues.append("{}/problem.md 仍含不需要的雜訊內容（書籍推銷、Effective ... updated 之類的更新註記；{}）。只刪那一句或那一段（含其中文翻譯），保留其餘題目內容".format(
                slug, "；".join("第 {} 行「{}…」".format(no, text) for no, text in promo[:5])))
    return issues + env_problems(slug, env_path)


def main():
    data = json.load(sys.stdin)
    session = data.get("session_id", "")
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            state = json.load(f)
    except (OSError, json.JSONDecodeError):
        return
    pending = state.get(session)
    if not pending:
        return
    slug, problem_dir = pending["problem"], pending["dir"]
    issues = problems(slug, os.path.join(problem_dir, "environment.sql"))
    if not issues:
        del state[session]
    else:
        pending["blocks"] = pending.get("blocks", 0) + 1
        if pending["blocks"] > MAX_BLOCKS:
            del state[session]
            issues = []
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f)
    if issues:
        reason = ("[check-setup hook] 新題目 {} 的建檔還沒完成：{}。請處理上述項目後才能結束"
                  "（environment.sql 依 .claude/templates/environment.sql 寫，載入用 bash .claude/scripts/setup-db.sh {}/environment.sql）。").format(
            slug, "；".join(issues), slug)
        print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # hook 壞掉不能卡住 Claude
        print(f"check-setup: {exc}", file=sys.stderr)
    sys.exit(0)
