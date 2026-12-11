#!/usr/bin/env python3
# ============================================================
# 檔案：log-conversation.py
# 功能：Claude Code 的 Stop hook（project 層級）。每一輪結束時，把「這一輪的 User 訊息 + Claude 回覆」
#       append 到 <problem_name>/<yyyyMMdd>/conversation.md，取代 CLAUDE.md 裡要 Claude 自己寫檔的步驟。
#
# 運作方式：
#   1. 從 stdin 取得 transcript_path，解析 JSONL，找出最後一則「真正的」使用者訊息
#      （type=user、非 isMeta、非 tool_result），以及它之後所有 assistant 的 text block。
#   2. 何時開始記：使用者訊息含「Checkmate」（不分大小寫，見 TRIGGER）那一輪開始記錄；
#      之後同一個 session 每一輪都記。貼 Jina 建檔的輪次（沒有觸發句）不會被記。
#      關閉記錄：使用者訊息含「Stalemate!」（見 STALEMATE）→ 該 session 停止記錄（含這一輪），直到下次 Checkmate!。
#   3. 寫進哪個「練習資料夾」(<name>/<yyyyMMdd>，<name> 底下要有 problem.md)：
#      優先用這一輪任何 tool_use（Read / Write / Edit / Bash…）提到的練習資料夾（取最後一個），
#      沒提到就用該 session 已啟動（armed）的資料夾。conversation.md 寫在該資料夾，每次練習各自一份。
#      若這一輪碰到的是另一個資料夾、且沒有觸發句，就不記（避免把新題建檔記進舊題）。
#   4. 依固定格式 append：  [---\n]### User\n<訊息>\n\n### Claude\n<回覆>\n
#      （第一筆不寫開頭的 ---，否則會被 VSCode 當成 YAML frontmatter；筆與筆之間留空行再放 ---）
#
# 重複觸發：同一輪若 Stop 被觸發多次（例如其他 Stop hook 擋下後 Claude 重寫），會用「session + 使用者訊息 uuid」
#           判斷，把上一次寫的那筆換成最新的，不會重複。狀態存在 ~/.cache，不污染專案。
# 安全：任何例外一律 exit 0，hook 壞掉不能卡住 Claude。只會動 conversation.md，不碰 problem.md / answer.sql。
# 手動試跑：echo '{"transcript_path":"...","cwd":"..."}' | python3 log-conversation.py
# ============================================================
import json
import os
import re
import sys

TRIGGER = re.compile(r"checkmate", re.IGNORECASE)  # 開始記錄的觸發詞，要換說法改這裡
STALEMATE = re.compile(r"stalemate[!！]", re.IGNORECASE)  # 關閉記錄的觸發詞（同一則訊息有 Checkmate 時以 Checkmate 為準）
ATTEMPT_DIR =re.compile(r"([^/\s\"'`\\]+/\d{8})(?!\d)")  # <problem_name>/<yyyyMMdd>
SYSTEM_REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.DOTALL)
STATE_FILE = os.path.expanduser("~/.cache/solve-data-lemur-log-state.json")


def load_entries(path):
    entries = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return entries


def user_text(entry):
    """回傳真正的使用者訊息文字；不是使用者輸入（tool_result、meta、sidechain）回傳 None。"""
    if entry.get("type") != "user" or entry.get("isMeta") or entry.get("isSidechain"):
        return None
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, str):
        text = content
    elif isinstance(content, list):
        if any(b.get("type") == "tool_result" for b in content if isinstance(b, dict)):
            return None
        text = "\n".join(b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text")
    else:
        return None
    text = SYSTEM_REMINDER.sub("", text).strip()
    return text or None


def assistant_blocks(entry):
    if entry.get("type") != "assistant" or entry.get("isSidechain"):
        return []
    content = (entry.get("message") or {}).get("content")
    return content if isinstance(content, list) else []


def find_folder(tool_inputs, project_dir):
    """在這一輪所有 tool_use 的參數中，取最後一個存在的「練習資料夾」（<題目>/<yyyyMMdd>）。
    題目資料夾必須有 problem.md，避免誤把其他 name/8 位數字 的路徑當成練習資料夾。"""
    for text in reversed(tool_inputs):
        for rel in reversed(ATTEMPT_DIR.findall(text)):
            folder = os.path.join(project_dir, rel)
            problem_md = os.path.join(project_dir, rel.split("/")[0], "problem.md")
            if os.path.isdir(folder) and os.path.isfile(problem_md):
                return folder
    return None


def main():
    data = json.load(sys.stdin)
    transcript = data.get("transcript_path")
    project_dir = os.environ.get("CLAUDE_PROJECT_DIR") or data.get("cwd") or os.getcwd()
    if not transcript or not os.path.isfile(transcript):
        return

    entries = load_entries(transcript)
    last_user = None
    for i, e in enumerate(entries):
        if user_text(e) is not None:
            last_user = i
    if last_user is None:
        return

    user_msg = user_text(entries[last_user])
    turn_uuid = entries[last_user].get("uuid") or str(last_user)

    texts, tool_uses = [], []
    for e in entries[last_user + 1:]:
        for b in assistant_blocks(e):
            if not isinstance(b, dict):
                continue
            if b.get("type") == "text" and b.get("text", "").strip():
                texts.append(b["text"].strip())
            elif b.get("type") == "tool_use":
                tool_uses.append(json.dumps(b.get("input") or {}, ensure_ascii=False))

    # transcript 可能還沒 flush 最後一段，以 stdin 的 last_assistant_message 補上
    last_msg = (data.get("last_assistant_message") or "").strip()
    if last_msg and (not texts or texts[-1] != last_msg):
        texts.append(last_msg)
    if not texts:
        return

    session = data.get("session_id", "")
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            state = json.load(f)
    except (OSError, json.JSONDecodeError):
        state = {}

    # 啟動：使用者訊息含 TRIGGER 才開始記錄，並把該練習資料夾標記為 armed；之後同一 session 每輪都記。
    # 建檔輪次沒有觸發句、也不是 armed 的資料夾，所以不會被記（中途貼新題的建檔輪次同理）。
    # 關閉：使用者訊息含 STALEMATE（且不含 TRIGGER）→ 清掉 armed，這一輪也不記；之後要再 Checkmate! 才會重新開始。
    if STALEMATE.search(user_msg) and not TRIGGER.search(user_msg):
        if (state.get(session) or {}).get("armed"):
            state[session]["armed"] = None
            with open(STATE_FILE, "w", encoding="utf-8") as f:
                json.dump(state, f)
        return
    armed = (state.get(session) or {}).get("armed")
    tool_folder = find_folder(tool_uses, project_dir)
    if TRIGGER.search(user_msg):
        folder = tool_folder or armed
    elif armed and (tool_folder is None or tool_folder == armed):
        folder = armed
    else:
        folder = None
    if not folder or not os.path.isdir(folder):
        return

    log_path = os.path.join(folder, "conversation.md")

    existing = b""
    if os.path.exists(log_path):
        with open(log_path, "rb") as f:
            existing = f.read()

    # 同一輪重複觸發：把上一次寫的那筆換掉
    prev = state.get(session)
    if prev and prev.get("uuid") == turn_uuid and prev.get("path") == log_path and prev.get("start", 0) <= len(existing):
        existing = existing[: prev["start"]]
    elif existing and not existing.endswith(b"\n\n"):
        # 上一筆與新的 "---" 之間要留空行，否則 Markdown 會把上一筆最後一行當成 setext heading
        existing += b"\n" if existing.endswith(b"\n") else b"\n\n"

    start = len(existing)
    # 檔案第一行不能是 "---"，否則 VSCode 等 parser 會當成 YAML frontmatter；只在「筆與筆之間」放分隔線
    sep = "---\n" if existing else ""
    entry_text = "{}### User\n{}\n\n### Claude\n{}\n".format(sep, user_msg, "\n\n".join(texts))
    with open(log_path, "wb") as f:
        f.write(existing + entry_text.encode("utf-8"))

    state[session] = {"uuid": turn_uuid, "path": log_path, "start": start, "armed": folder}
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # hook 壞掉不能卡住 Claude
        print(f"log-conversation: {exc}", file=sys.stderr)
    sys.exit(0)
