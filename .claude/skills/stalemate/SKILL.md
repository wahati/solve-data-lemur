---
name: stalemate
description: 關閉 conversation.md 記錄，直到下次 /checkmate。只由使用者手動輸入 /stalemate 觸發。
disable-model-invocation: true
allowed-tools: Bash(python3 .claude/scripts/logctl.py:*)
---

記錄開關（載入這個 skill 時已由 harness 執行，不是你要做的事）：

!`python3 .claude/scripts/logctl.py off ${CLAUDE_SESSION_ID}`

只用一句話回報上面那行的結果，不要做其他事，也不要檢查任何答案。
