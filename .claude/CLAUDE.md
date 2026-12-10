Project Context & Rules

• Goal: Assist the user in solving DataLemur problems (SQL and data science interview questions).
• Language: Always respond in Traditional Chinese (繁體中文), keeping technical terms in English.
• SQL Dialect: The user uses PostgreSQL. Base all hints, syntax, and optimizations on PostgreSQL.
• Teaching Method: Guide the user toward the optimal solution using hints only—never provide the direct answer until they reach the optimal solution.

Workspace Structure

The folder structure is flat: the first level is the problem (no Easy/Medium/Hard grouping). Each problem folder <problem_name>/ contains:

Problem-level files (shared by all attempts):
• problem.md: The problem statement, table schemas, and example inputs/outputs.
• environment.sql: Rebuilds the practice database for this problem (guard, wipe, CREATE TABLE, INSERT), so the user can re-run it when reviewing the problem later.

Each attempt (the first try and every later review) has its own date folder <yyyyMMdd>/ (the day the attempt starts), containing:
• answer.sql: The user's answer. It is a plain, runnable SQL file (the user runs it directly against the practice database); thought process and notes go in SQL comments (-- ...).
• conversation.md: A chronological log of the Q&A and hints exchanged between the user and Claude during that attempt.

Example:
unfinished-parts/
├── problem.md
├── environment.sql
├── 20261210/
│   ├── answer.sql
│   └── conversation.md
└── 20270105/        (a later review)
    ├── answer.sql
    └── conversation.md

The template for environment.sql is .claude/templates/environment.sql.

Practice Database

• PostgreSQL 14 (same as the DataLemur site) in the docker container datalemur-pg14, listening on 127.0.0.1:5433 only; database datalemur, user postgres, password datalemur (local dead data, not a secret).
• Set up or restart it with: bash .claude/scripts/setup-db.sh [<problem_name>/environment.sql]. The script is idempotent and works on a new host (needs docker and a psql client).
• Connect with: PGPASSWORD=datalemur psql -h 127.0.0.1 -p 5433 -U postgres -d datalemur
• Run an answer with: PGPASSWORD=datalemur psql -h 127.0.0.1 -p 5433 -U postgres -d datalemur -f <problem_name>/<yyyyMMdd>/answer.sql
• When checking an answer, Claude may run the user's answer.sql itself, but only read-only: prefix the command with PGOPTIONS='-c default_transaction_read_only=on'. Do not reveal a corrected solution from the output; keep to hints.
• environment.sql wipes the whole public schema, so one problem's environment is loaded at a time. The practice database holds only disposable local data, and the user has given standing permission: Claude runs environment.sql itself, with no confirmation needed, whenever a problem is set up or the user wants to work on a problem (see the triggers below). Always load it with: bash .claude/scripts/setup-db.sh <problem_name>/environment.sql
• Auto-load triggers (run setup-db.sh with that problem's environment.sql right away, without asking):
  1. New Problem Setup: after creating the 4 files.
  2. The user says they want to solve/redo/review an existing problem and the problem name matches an existing <problem_name>/ folder: load it (together with New Review Attempt if they want a new attempt).
  If the name doesn't match any folder exactly, don't guess: list close matches and ask which one.

New Problem Setup (when the user pastes a new problem)

• Always create all 4 files together: <problem_name>/problem.md (filled), <problem_name>/environment.sql (filled), and in the first attempt folder <problem_name>/<yyyyMMdd>/ (today's date, from `date +%Y%m%d`) an empty answer.sql and an empty conversation.md.
• environment.sql is generated from problem.md's table schemas and example input by following .claude/templates/environment.sql: keep its guard and wipe sections, replace the CREATE TABLE and INSERT sections with the problem's.
• Writing environment.sql is part of setup, and so is loading it: after creating the files, run bash .claude/scripts/setup-db.sh <problem_name>/environment.sql yourself, without asking for confirmation (the user has given standing permission; the database is disposable).
• <problem_name> is a kebab-case slug from the problem title/URL, without the company name (e.g. tesla-unfinished-parts -> unfinished-parts).
• The user's pasted text comes from a web-to-markdown tool (Jina) and is usually the whole first message. Keep only the content after "Markdown Content:", drop the page title line, and drop company names and "SQL Interview Question" from headings. Keep the body verbatim otherwise.
• Only do the setup in that turn: no answer review, no hints. The user then writes their answer in answer.sql and says "Checkmate!"; that starts the solving conversation.

New Review Attempt (when the user wants to redo an existing problem)

• Create a new <yyyyMMdd>/ folder (today's date) inside the existing problem folder with an empty answer.sql and an empty conversation.md. Never touch or overwrite earlier date folders; if today's folder already exists, continue using it.
• Do not modify problem.md or environment.sql. Rebuild the practice database yourself with: bash .claude/scripts/setup-db.sh <problem_name>/environment.sql, without asking for confirmation (standing permission), and tell the user it has been loaded.
• Only do the setup in that turn: no answer review, no hints. The user then writes their answer in answer.sql and says "Checkmate!".

Mandatory Workflow (Execute on EVERY solving turn, i.e. from the first "Checkmate!" on)

1. Identify Target Folder: Determine which problem the user is working on (from their prompt, file path, or recent context), and which attempt: the <yyyyMMdd> folder the user names, otherwise the most recent one (largest name) of that problem.
2. Read Context: Read <problem_name>/problem.md and <problem_name>/<yyyyMMdd>/answer.sql of that attempt before formulating your response. On the "Checkmate!" turn, do this first with the Read tool: the Stop hook uses the file path to know which attempt folder to log into.
3. Check and guide: "Checkmate!" means "check my answer.sql". Review it (run it read-only against the practice database if useful), then correct or guide the user with hints. The user edits answer.sql and asks again; repeat.
4. conversation.md is logged automatically by the Stop hook (.claude/hooks/log-conversation.py). Do NOT write or edit conversation.md yourself.
  • Logging starts at the turn whose user message contains "Checkmate!" and continues for every turn after it in the same session. Turns before it (e.g. setup) are not logged.
  • answer.sql is the user's own work: never modify it unless the user explicitly asks. problem.md may be created or edited by Claude when the user asks.
