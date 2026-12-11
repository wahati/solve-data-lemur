## Unfinished Parts

Tesla is investigating production bottlenecks and they need your help to extract the relevant data. Write a query to determine which parts have begun the assembly process but are not yet finished.

Tesla 正在調查 production bottlenecks, 需要你協助擷取相關資料。寫一個 query, 找出哪些 parts 已經開始 assembly process 但尚未完成。

Assumptions:

假設:

*   `parts_assembly` table contains all parts currently in production, each at varying stages of the assembly process.
    *   `parts_assembly` table 包含目前所有正在 production 的 parts, 各自處於 assembly process 的不同階段。
*   An unfinished part is one that lacks a `finish_date`.
    *   尚未完成的 part 是指沒有 `finish_date` 的 part。

This question is straightforward, so let's approach it with simplicity in both thinking and solution.

這題很直接, 所以思考方式和解法都盡量保持簡單。

### `parts_assembly` Table

| Column Name | Type |
| --- | --- |
| part | string |
| finish_date | datetime |
| assembly_step | integer |

### `parts_assembly` Example Input

| part | finish_date | assembly_step |
| --- | --- | --- |
| battery | 01/22/2022 00:00:00 | 1 |
| battery | 02/22/2022 00:00:00 | 2 |
| battery | 03/22/2022 00:00:00 | 3 |
| bumper | 01/22/2022 00:00:00 | 1 |
| bumper | 02/22/2022 00:00:00 | 2 |
| bumper |  | 3 |
| bumper |  | 4 |

### Example Output

| part | assembly_step |
| --- | --- |
| bumper | 3 |
| bumper | 4 |

### Explanation

The bumpers in step 3 and 4 are the only item that remains unfinished as it lacks a recorded finish date.

step 3 和 4 的 bumper 是唯一尚未完成的項目, 因為它們沒有記錄 finish date。

The dataset you are querying against may have different input & output - **this is just an example**!

你實際查詢的 dataset 可能有不同的 input 與 output, **這只是一個範例**!
