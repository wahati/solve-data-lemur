-- ============================================================
-- environment.sql：重建「Laptop vs. Mobile Viewership」練習環境
-- 用法：bash .claude/scripts/setup-db.sh laptop-mobile-viewership/environment.sql
-- 注意：會清空 public schema 的所有物件，只能對專用的 datalemur database 執行。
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

-- (3) 建表
CREATE TABLE viewership (
  user_id     integer,
  device_type text,
  view_time   timestamp
);

-- (4) 範例資料（來自 problem.md 的 Example Input；日期 MM/DD/YYYY 要轉成 YYYY-MM-DD，空白值用 NULL）
INSERT INTO viewership (user_id, device_type, view_time) VALUES
  (123, 'tablet', '2022-01-02 00:00:00'),
  (125, 'laptop', '2022-01-07 00:00:00'),
  (128, 'laptop', '2022-02-09 00:00:00'),
  (129, 'phone',  '2022-02-09 00:00:00'),
  (145, 'tablet', '2022-02-24 00:00:00');
