-- ============================================================
-- environment.sql：重建「Average Post Hiatus (Part 1)」練習環境
-- 用法：bash .claude/scripts/setup-db.sh average-post-hiatus-1/environment.sql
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
CREATE TABLE posts (
  user_id      integer,
  post_id      integer,
  post_content text,
  post_date    timestamp
);

-- (4) 範例資料（來自 problem.md 的 Example Input；日期 MM/DD/YYYY 要轉成 YYYY-MM-DD，空白值用 NULL）
-- 注意：user_id 是 integer，範例裡的 004239 載入後會是 4239（前導零不會保留）；字串裡的單引號要寫成兩個 ''。
INSERT INTO posts (user_id, post_id, post_content, post_date) VALUES
  (151652, 599415, 'Need a hug', '2021-07-10 12:00:00'),
  (661093, 624356, 'Bed. Class 8-12. Work 12-3. Gym 3-5 or 6. Then class 6-10. Another day that''s gonna fly by. I miss my girlfriend', '2021-07-29 13:00:00'),
  (004239, 784254, 'Happy 4th of July!', '2021-07-04 11:00:00'),
  (661093, 442560, 'Just going to cry myself to sleep after watching Marley and Me.', '2021-07-08 14:00:00'),
  (151652, 111766, 'I''m so done with covid - need travelling ASAP!', '2021-07-12 19:00:00');
