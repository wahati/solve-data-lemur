-- ============================================================
-- environment.sql 範本：重建「<題目名稱>」練習環境
-- 用法：bash .claude/scripts/setup-db.sh <problem_name>/environment.sql
--       或：PGPASSWORD=datalemur psql -h 127.0.0.1 -p 5433 -U postgres -d datalemur -f environment.sql
-- 注意：會清空 public schema 的所有物件，只能對專用的 datalemur database 執行。
--
-- 產生新題目的 environment.sql 時：保留 (1) guard、(2) 清空 這兩段不動，
-- 把 (3) 建表、(4) 資料換成該題 problem.md 的 table schema 與 Example Input。
-- 型別對應：string -> text、datetime -> timestamp、integer -> integer。
-- ============================================================

-- (1) 安全檢查：不是 datalemur 就中止，避免誤刪其他 database
SELECT current_database() <> 'datalemur' AS wrong_db \gset
\if :wrong_db
  \echo 'Abort: 目前連線的 database 不是 datalemur，未執行任何動作'
  \quit
\endif

-- (2) 清空
DROP SCHEMA public CASCADE;
CREATE SCHEMA public;

-- (3) 建表（以下為範例，請換成該題的 table）
CREATE TABLE parts_assembly (
  part          text,
  finish_date   timestamp,
  assembly_step integer
);

-- (4) 範例資料（來自 problem.md 的 Example Input；日期 MM/DD/YYYY 要轉成 YYYY-MM-DD，空白值用 NULL）
INSERT INTO parts_assembly (part, finish_date, assembly_step) VALUES
  ('battery', '2022-01-22 00:00:00', 1),
  ('battery', '2022-02-22 00:00:00', 2),
  ('battery', '2022-03-22 00:00:00', 3),
  ('bumper',  '2022-01-22 00:00:00', 1),
  ('bumper',  '2022-02-22 00:00:00', 2),
  ('bumper',  NULL,                  3),
  ('bumper',  NULL,                  4);
