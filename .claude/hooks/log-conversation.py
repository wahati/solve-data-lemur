#!/usr/bin/env python3
# ============================================================
# 檔案：log-conversation.py
# 功能：Claude Code 的 Stop hook（project 層級）。每一輪結束時，把「這一輪的 User 訊息 + Claude 回覆」
#       append 到 <problem_name>/<yyyyMMdd>/conversation.md，取代 CLAUDE.md 裡要 Claude 自己寫檔的步驟。
#
# 開關：不再比對訊息裡的文字。記錄開或關、記到哪個資料夾，全部看狀態檔
#       ~/.cache/solve-data-lemur-log-state.json（以 session_id 為 key），由 /checkmate、/stalemate 這兩個 skill
#       透過 .claude/scripts/logctl.py 改寫（skill 載入時由 harness 直接執行）。欄位：
#         armed   記錄到哪個練習資料夾（絕對路徑）；None / 不存在 = 關閉，這個 hook 什麼都不做
#         submit  True = 這一輪是 /checkmate（提交答案），要附上 answer.sql 快照；用完由本 hook 清掉
#         uuid / path / start / answered  本 hook 的去重資訊
#
# 運作方式：
#   1. 從 stdin 取得 transcript_path，解析 JSONL，找出最後一則「真正的」使用者訊息
#      （type=user、非 isMeta、非 tool_result），以及它之後所有 assistant 的 text block。
#      斜線指令（/checkmate）在 transcript 裡是 <command-name> 標籤，這裡會還原成 "/checkmate 參數"。
#   2. 依固定格式 append：  [---\n][### User Answer\n```sql\n<answer.sql>\n```\n\n]### User\n<訊息>\n\n### Claude\n<回覆>\n
#      "### User Answer" 只出現在 /checkmate 那一輪，內容是寫入當下的 answer.sql；空檔不寫。
#      第一筆不寫開頭的 ---，否則會被 VSCode 當成 YAML frontmatter；筆與筆之間留空行再放 ---。
#
# 重複觸發：同一輪若 Stop 被觸發多次（例如其他 Stop hook 擋下後 Claude 重寫），會用「session + 使用者訊息 uuid」
#           判斷，把上一次寫的那筆換成最新的，不會重複（答案快照也會保留）。
# 安全：任何例外一律 exit 0，hook 壞掉不能卡住 Claude。只會動 conversation.md，不碰 problem.md / answer.sql。
# 手動試跑：echo '{"transcript_path":"...","session_id":"..."}' | python3 log-conversation.py
# ============================================================
import json
import os
import re
import sys

SYSTEM_REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.DOTALL)
COMMAND_NAME = re.compile(r"<command-name>\s*/?([^<\s]+)\s*</command-name>")
COMMAND_ARGS = re.compile(r"<command-args>(.*?)</command-args>", re.DOTALL)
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
    cmd = COMMAND_NAME.search(text)
    if cmd:  # 斜線指令：還原成使用者實際打的 "/name args"
        args = COMMAND_ARGS.search(text)
        text = "/" + cmd.group(1) + ((" " + args.group(1).strip()) if args and args.group(1).strip() else "")
    return text or None


def assistant_blocks(entry):
    if entry.get("type") != "assistant" or entry.get("isSidechain"):
        return []
    content = (entry.get("message") or {}).get("content")
    return content if isinstance(content, list) else []


def answer_block(folder):
    """/checkmate 那一輪：把當下的 answer.sql 做成 '### User Answer' 區塊。檔案不存在或是空的就回傳空字串。
    內容若含 ``` 就把外層 fence 拉長，避免 Markdown 被截斷。"""
    try:
        with open(os.path.join(folder, "answer.sql"), encoding="utf-8") as f:
            code = f.read().strip("\n").rstrip()
    except OSError:
        return ""
    if not code.strip():
        return ""
    fence = "```"
    while fence in code:
        fence += "`"
    return "### User Answer\n{}sql\n{}\n{}\n\n".format(fence, code, fence)


def main():
    data = json.load(sys.stdin)
    session = data.get("session_id", "")
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            state = json.load(f)
    except (OSError, json.JSONDecodeError):
        return
    sess = state.get(session) or {}
    folder = sess.get("armed")
    if not folder or not os.path.isdir(folder):  # 關閉（或從沒開過）：什麼都不記
        return

    transcript = data.get("transcript_path")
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

    texts = []
    for e in entries[last_user + 1:]:
        for b in assistant_blocks(e):
            if isinstance(b, dict) and b.get("type") == "text" and b.get("text", "").strip():
                texts.append(b["text"].strip())
    # transcript 可能還沒 flush 最後一段，以 stdin 的 last_assistant_message 補上
    last_msg = (data.get("last_assistant_message") or "").strip()
    if last_msg and (not texts or texts[-1] != last_msg):
        texts.append(last_msg)
    if not texts:
        return

    log_path = os.path.join(folder, "conversation.md")
    existing = b""
    if os.path.exists(log_path):
        with open(log_path, "rb") as f:
            existing = f.read()

    # 同一輪重複觸發：把上一次寫的那筆換掉
    same_turn = (sess.get("uuid") == turn_uuid and sess.get("path") == log_path
                 and sess.get("start", 0) <= len(existing))
    if same_turn:
        existing = existing[: sess["start"]]
    elif existing and not existing.endswith(b"\n\n"):
        # 上一筆與新的 "---" 之間要留空行，否則 Markdown 會把上一筆最後一行當成 setext heading
        existing += b"\n" if existing.endswith(b"\n") else b"\n\n"

    # /checkmate 那一輪（submit 旗標）才附上當下的 answer.sql；同一輪重複觸發時沿用上次的決定
    answered = bool(sess.get("submit")) or (same_turn and bool(sess.get("answered")))
    answer = answer_block(folder) if answered else ""

    start = len(existing)
    sep = "---\n" if existing else ""
    entry_text = "{}{}### User\n{}\n\n### Claude\n{}\n".format(sep, answer, user_msg, "\n\n".join(texts))
    with open(log_path, "wb") as f:
        f.write(existing + entry_text.encode("utf-8"))

    state[session] = {"uuid": turn_uuid, "path": log_path, "start": start, "armed": folder,
                      "submit": False, "answered": answered}
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:  # hook 壞掉不能卡住 Claude
        print(f"log-conversation: {exc}", file=sys.stderr)
    sys.exit(0)
