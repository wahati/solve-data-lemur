## Laptop vs. Mobile Viewership

Assume you're given the table on user viewership categorised by device type where the three types are laptop, tablet, and phone.

假設你拿到一張依 device type 分類的 user viewership table, 其中 device type 有三種: laptop、tablet 和 phone。

Write a query that calculates the total viewership for laptops and mobile devices where mobile is defined as the sum of tablet and phone viewership. Output the total viewership for laptops as `laptop_reviews` and the total viewership for mobile devices as `mobile_views`.

寫一個 query, 計算 laptop 和 mobile devices 的 total viewership, 其中 mobile 定義為 tablet 與 phone viewership 的總和。將 laptop 的 total viewership 輸出為 `laptop_reviews`, mobile devices 的 total viewership 輸出為 `mobile_views`。

### `viewership` Table

| Column Name | Type |
| --- | --- |
| user_id | integer |
| device_type | string ('laptop', 'tablet', 'phone') |
| view_time | timestamp |

### `viewership` Example Input

| user_id | device_type | view_time |
| --- | --- | --- |
| 123 | tablet | 01/02/2022 00:00:00 |
| 125 | laptop | 01/07/2022 00:00:00 |
| 128 | laptop | 02/09/2022 00:00:00 |
| 129 | phone | 02/09/2022 00:00:00 |
| 145 | tablet | 02/24/2022 00:00:00 |

### Example Output

| laptop_views | mobile_views |
| --- | --- |
| 2 | 3 |

### Explanation

Based on the example input, there are a total of 2 laptop views and 3 mobile views.

根據 example input, 總共有 2 個 laptop views 和 3 個 mobile views。

The dataset you are querying against may have different input & output - **this is just an example**!

你實際查詢的 dataset 可能有不同的 input 與 output, **這只是一個範例**!
