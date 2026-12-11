---
name: checkmate
description: 提交 answer.sql：開啟（或持續）conversation.md 記錄，並請 Claude 檢查答案、給 hint。只由使用者手動輸入 /checkmate 觸發。
disable-model-invocation: true
allowed-tools: Bash(python3 .claude/scripts/logctl.py:*)
argument-hint: "[題目 或 題目/yyyyMMdd，省略則自動選最近修改 answer.sql 的資料夾]"
---

記錄開關（載入這個 skill 時已由 harness 執行，不是你要做的事）：

!`python3 .claude/scripts/logctl.py on ${CLAUDE_SESSION_ID} "$ARGUMENTS"`

使用者提交了 answer.sql，請照 .claude/CLAUDE.md 的 Mandatory Workflow 處理：

1. 上面那行訊息裡的資料夾就是這次要檢查的練習資料夾。如果訊息顯示「錯誤」，只要告訴使用者錯誤內容，不要檢查答案。
2. 先用 Read 讀該題的 `problem.md` 與該資料夾的 `answer.sql`。
3. 用 read-only 模式（`PGOPTIONS='-c default_transaction_read_only=on'`）跑 answer.sql，只給 hint，到最佳解之前不給完整答案。
4. 不要自己寫或改 `conversation.md`（由 Stop hook 記錄），也不要修改 `answer.sql`。
