#!/usr/bin/env python3
# ============================================================
# 檔案：logctl.py
# 功能：conversation.md 記錄的「開關」。由 /checkmate、/stalemate 這兩個 skill 以 inline shell（!`...`）呼叫，
#       skill 載入時由 harness 直接執行，不靠 Claude 決定要不要跑。
#       只負責改狀態檔；真正寫 conversation.md 的是 Stop hook（log-conversation.py），它每次都讀這份狀態檔。
#
# 用法：
#   logctl.py on  <session_id> [<題目> | <題目>/<yyyyMMdd>]   開啟記錄，並標記「這一輪是提交答案」
#   logctl.py off <session_id>                                關閉記錄
#   - on 沒給題目：自動選「answer.sql 最近被修改過」的練習資料夾；只給題目：選該題最大的日期資料夾。
#
# 狀態檔：~/.cache/solve-data-lemur-log-state.json（以 session_id 為 key），欄位：
#   armed   目前記錄到哪個練習資料夾（絕對路徑），None = 關閉
#   submit  True = 下一次 Stop 要附上 answer.sql 快照（Stop hook 用完會清掉）
#   uuid / path / start / answered  Stop hook 自己的去重資訊，這裡一律保留不動
# 輸出：一行狀態訊息（會被 skill 載入時嵌進 prompt，Claude 看得到）。
# ============================================================
import glob
import json
import os
import re
import sys

STATE_FILE = os.path.expanduser("~/.cache/solve-data-lemur-log-state.json")
PROJECT_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
ATTEMPT = re.compile(r"^\d{8}$")


def load_state():
    try:
        with open(STATE_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return {}


def save_state(state):
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f)


def is_attempt(folder):
    return os.path.isdir(folder) and os.path.isfile(os.path.join(os.path.dirname(folder), "problem.md"))


def latest_attempt(problem_dir):
    dates = sorted(d for d in os.listdir(problem_dir) if ATTEMPT.match(d) and os.path.isdir(os.path.join(problem_dir, d)))
    return os.path.join(problem_dir, dates[-1]) if dates else None


def pick_folder(arg):
    arg = (arg or "").strip().strip("/")
    if arg:
        parts = arg.split("/")
        problem_dir = os.path.join(PROJECT_DIR, parts[0])
        if len(parts) == 1:
            folder = latest_attempt(problem_dir) if os.path.isdir(problem_dir) else None
        else:
            folder = os.path.join(PROJECT_DIR, parts[0], parts[1])
        if folder and is_attempt(folder):
            return folder, None
        return None, "找不到練習資料夾「{}」（要有 <題目>/problem.md 與 <題目>/<yyyyMMdd>/）".format(arg)
    candidates = [p for p in glob.glob(os.path.join(PROJECT_DIR, "*", "????????", "answer.sql"))
                  if is_attempt(os.path.dirname(p))]
    if not candidates:
        return None, "專案裡找不到任何練習資料夾（<題目>/<yyyyMMdd>/answer.sql）"
    return os.path.dirname(max(candidates, key=os.path.getmtime)), None


def main(argv):
    if len(argv) < 3 or argv[1] not in ("on", "off"):
        print("[logctl] 用法：logctl.py on|off <session_id> [<題目>[/<yyyyMMdd>]]")
        return
    action, session = argv[1], argv[2].strip()
    if not session or "${" in session:
        print("[logctl] 錯誤：沒有拿到 session id（${CLAUDE_SESSION_ID} 沒被替換），記錄狀態沒有更動")
        return
    state = load_state()
    entry = state.get(session) or {}
    if action == "off":
        entry.update({"armed": None, "submit": False})
        state[session] = entry
        save_state(state)
        print("[logctl] 記錄已關閉：之後的輪次不會寫入 conversation.md，直到下次 /checkmate")
        return
    folder, err = pick_folder(" ".join(argv[3:]))
    if err:
        print("[logctl] 錯誤：{}。記錄狀態沒有更動".format(err))
        return
    entry.update({"armed": folder, "submit": True})
    state[session] = entry
    save_state(state)
    print("[logctl] 記錄已開啟：{}（這一輪會附上 answer.sql 快照）".format(os.path.relpath(folder, PROJECT_DIR)))


if __name__ == "__main__":
    try:
        main(sys.argv)
    except Exception as exc:  # 不能讓 skill 載入失敗
        print("[logctl] 錯誤：{}".format(exc))
    sys.exit(0)
