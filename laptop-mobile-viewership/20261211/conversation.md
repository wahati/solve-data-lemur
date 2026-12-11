### User Answer
```sql
WITH lvs AS (
    SELECT COUNT(*) AS laptop_views, 1 AS joint
    FROM viewership vs
    WHERE vs.device_type = 'laptop'
),
mvs AS (
    SELECT COUNT(*) AS mobile_views, 1 AS joint
    FROM viewership vs
    WHERE vs.device_type IN ('phone', 'tablet')
)
SELECT lvs.laptop_views, mvs.mobile_views
FROM lvs
JOIN mvs
ON lvs.joint = mvs.joint
```

### User
Checkmate!

### Claude
你的答案是對的:輸出是 `2 | 3`,和 Example Output 一致。不過還不是最佳解,我先給方向,不給答案。

**目前的做法:**
- `lvs` 和 `mvs` 各掃了一次 `viewership`,共 2 次。
- 為了把兩個單列結果接起來,你加了一個常數欄位 `joint`,再用 `JOIN` 合併。

**可以想一想:**
1. 兩個 CTE 讀的是同一張 table,只是 `WHERE` 條件不同。能不能只掃 1 次?
2. 如果 aggregate function 可以「各自帶著自己的條件」去計算,還需要把資料拆成兩份再 `JOIN` 嗎?
3. 要讓 aggregate 只計入符合條件的列,有兩個方向可以查:
   - 用 `CASE WHEN` 把不符合的列變成 `NULL`,再看 `COUNT(欄位)` 和 `COUNT(*)` 對 `NULL` 的處理差異。
   - PostgreSQL 專屬的語法:aggregate function 後面可以接一個子句來限制它處理的列。這在其他 SQL dialect 不一定有。

**對你的答案的小提醒(不影響結果):**
- 如果某一類 device 完全沒有資料,現在的寫法仍然會回傳 `0`,因為 `COUNT(*)` 沒有 `GROUP BY` 時永遠回傳一列。這點你處理得沒問題。
- 兩個 CTE 裡的 alias 都叫 `vs`,可以保留,但改成一次掃描後就不需要了。

請試著把它改成只掃 1 次的寫法,改好再喊 `Checkmate!`。

---
### User Answer
```sql
SELECT 
COUNT(CASE WHEN device_type = 'laptop' THEN 1 END) AS laptop_views,
COUNT(CASE WHEN device_type IN ('phone', 'tablet') THEN 1 END) AS mobile_views
FROM viewership;
```

### User
Checkmate!

### Claude
這個答案是最佳解,可以收了。輸出是 `2 | 3`,和 Example Output 一致。

**這個答案好在哪:**
- **只掃 1 次:** 原本兩個 CTE 掃 2 次,加上用常數 `joint` 做的 `JOIN`,現在這些都不需要了。
- **`CASE WHEN` 沒寫 `ELSE`:** 不符合條件的列會變成 `NULL`,而 `COUNT(欄位)` 不計 `NULL`,所以只會數到符合條件的列。這是這種寫法的關鍵。
- **空 table 或某類沒資料:** `COUNT` 會回傳 `0`。如果改用 `SUM(CASE WHEN ... THEN 1 ELSE 0 END)`,在整張 table 沒資料時會回傳 `NULL`,所以你用 `COUNT` 比較穩。

**既然你已經到最佳解,可以告訴你另一個寫法。** PostgreSQL 的 aggregate 可以直接接 `FILTER` 子句:

```sql
COUNT(*) FILTER (WHERE device_type = 'laptop') AS laptop_views
```

效能和你的寫法一樣,但意圖更直接。缺點是不是標準 SQL(MySQL、SQL Server 不支援),所以面試時如果對方用別的 dialect,你的 `CASE WHEN` 寫法反而更通用。

**小地方(不影響結果):** 第 1 行 `SELECT ` 後面有一個多餘的空格,第 2、3 行沒縮排。

這題做完了。需要的話,我可以把這輪之前未 commit 的所有檔案一起 commit 並 push。你也可以直接貼下一題。
