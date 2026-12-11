---
### User
/home/wahati/repos/me/solve-data-lemur/unfinished-parts/20261210/answer.sql, 這一題，Checkmate!

### Claude
你的答案是對的。

我用 read-only 模式跑了 `answer.sql`,輸出是 `bumper` 的 step 3 和 4,和範例一致。

- **條件:** `finish_date IS NULL` 是判斷 `NULL` 的正確寫法。`= NULL` 永遠不會成立。
- **欄位:** 只 `SELECT` 題目要的 `part` 和 `assembly_step`。
- **簡化:** 只有一張 table,所以 `pa` 這個 alias 可以省略。這只是風格上的小地方,不影響結果。

這題可以算完成了。

---
### User
這題就這麼簡單嗎？

### Claude
對,這題就是這麼簡單。題目自己也寫了 "This question is straightforward, so let's approach it with simplicity in both thinking and solution."。

考點只有一個:**用 `IS NULL` 判斷缺值**。沒有 `JOIN`、`GROUP BY` 或 subquery 的必要。

有幾個地方值得你留意,面試時比較容易被追問:

- **`NULL` 的比較:** `finish_date = NULL` 會回傳 `NULL`(不是 `TRUE`),所以什麼都查不到。一定要用 `IS NULL`。
- **反向條件:** 如果要找「已完成」的,用 `IS NOT NULL`,不是 `!= NULL`。
- **空字串不是 `NULL`:** 這題的 `finish_date` 是 `datetime`,缺值就是 `NULL`。如果欄位是 string 型別,資料裡可能混有空字串 `''`,那時 `IS NULL` 會漏掉它們。

你有沒有看到什麼地方讓你覺得可能不只這樣?告訴我你的疑慮,我可以針對那一點說明。
