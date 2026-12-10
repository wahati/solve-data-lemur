#!/usr/bin/env bash
# ============================================================
# setup-db.sh：建立 DataLemur 練習用的 PostgreSQL 14 環境（與網站版本一致）
#
# 需求：docker、psql client（任何版本皆可連 14）。
# 用法：
#   bash .claude/scripts/setup-db.sh                                  # 只建立／啟動 container
#   bash .claude/scripts/setup-db.sh <problem_name>/environment.sql  # 順便載入該題環境
#
# 設計：
#   - container 名稱 datalemur-pg14，只綁 127.0.0.1:5433（不對外、不與本機 5432 衝突）。
#   - 不掛 volume：資料是死資料，由各題的 environment.sql 重建；刪掉 container 即乾淨。
#   - 可重複執行：container 已存在就只確保它在執行。
#
# 之後手動連線：
#   PGPASSWORD=datalemur psql -h 127.0.0.1 -p 5433 -U postgres -d datalemur
# 重置整個環境：
#   docker rm -f datalemur-pg14 && bash .claude/scripts/setup-db.sh
# ============================================================
set -euo pipefail

NAME=datalemur-pg14
PORT=5433
export PGPASSWORD=datalemur

if docker ps -a --format '{{.Names}}' | grep -qx "$NAME"; then
  docker start "$NAME" >/dev/null
  echo "container $NAME 已存在，已確保啟動"
else
  docker run -d --name "$NAME" \
    -e POSTGRES_PASSWORD=datalemur \
    -e POSTGRES_DB=datalemur \
    -p 127.0.0.1:${PORT}:5432 \
    --restart unless-stopped \
    postgres:14 >/dev/null
  echo "已建立 container $NAME（postgres:14, port $PORT）"
fi

# 等 server 可以接受連線（初始化時會短暫重啟一次，所以要連續確認兩次）
ok=0
for _ in $(seq 1 60); do
  if docker exec "$NAME" pg_isready -U postgres -d datalemur -q; then
    ok=$((ok + 1)); [ "$ok" -ge 2 ] && break
  else
    ok=0
  fi
  sleep 1
done
[ "$ok" -ge 2 ] || { echo "等待 PostgreSQL 逾時" >&2; exit 1; }
echo "PostgreSQL 已就緒"

if [ $# -ge 1 ]; then
  psql -h 127.0.0.1 -p "$PORT" -U postgres -d datalemur -v ON_ERROR_STOP=1 -f "$1"
  echo "已載入 $1"
fi
