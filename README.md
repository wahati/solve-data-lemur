# solve-data-lemur
This repo sets up an environment for solving DataLemur SQL questions, while also enabling Claude Code to help users learn how to solve them.

## 資料夾結構

第一層就是題目，不分難度。

```
<problem_name>/
├── problem.md          題目、table schema、範例輸入輸出
├── environment.sql     重建該題練習資料庫（檢查、清空、建表、塞資料）
└── <yyyyMMdd>/         每次練習一個資料夾（第一次解題、之後每次複習）
    ├── answer.sql      該次的答案，可直接用 psql 執行；筆記寫成 SQL 註解
    └── conversation.md 該次與 Claude 的問答紀錄（由 Stop hook 自動寫入）
```

`.claude/templates/environment.sql` 是產生新題目 `environment.sql` 的範本。

## 在新主機上建立環境

需求：`docker`、`psql` client、`python3`（Stop hook 使用）。

```bash
# 建立（或啟動）PostgreSQL 14 container，並載入某一題的環境
bash .claude/scripts/setup-db.sh <problem_name>/environment.sql

# 連線
PGPASSWORD=datalemur psql -h 127.0.0.1 -p 5433 -U postgres -d datalemur

# 直接執行某次練習的答案
PGPASSWORD=datalemur psql -h 127.0.0.1 -p 5433 -U postgres -d datalemur -f <problem_name>/<yyyyMMdd>/answer.sql

# 重置整個環境
docker rm -f datalemur-pg14 && bash .claude/scripts/setup-db.sh
```

- Container 名稱為 `datalemur-pg14`，版本與 DataLemur 網站一致（PostgreSQL 14），只綁 `127.0.0.1:5433`。
- 沒有掛 volume，資料都是練習用的死資料。`environment.sql` 會清空整個 `public` schema，一次只會載入一題的環境，並且只會在 database 為 `datalemur` 時執行。

## 使用方式

1. **新題目**：把從 Jina 抓下來的 Markdown 貼給 Claude，它會建立 `problem.md`、`environment.sql`，以及當天日期資料夾裡空的 `answer.sql`、`conversation.md`。這一輪只建檔，不批改。
2. **複習舊題**：告訴 Claude 要複習哪一題，它會建立新的日期資料夾，不會動舊的紀錄；再用上面的指令重建該題環境。
3. **解題**：自己在當天的 `answer.sql` 寫答案、用 `psql -f` 跑跑看，準備好就跟 Claude 說 **`Checkmate!`**。Claude 會檢查 `answer.sql` 並用 hint 引導，你修改後再說一次，反覆直到寫出最佳解。
4. **對話紀錄**：`.claude/hooks/log-conversation.py` 從你第一次說 `Checkmate!` 的那一輪開始，每一輪結束時把對話 append 到該次練習的 `conversation.md`。建檔輪次不會被記錄。

規則細節見 `.claude/CLAUDE.md`。
