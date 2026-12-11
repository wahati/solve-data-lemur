# ============================================================
# 檔案：problem_filters.py
# 功能：共用模組（不是 hook）。判斷 problem.md 裡不需要的雜訊段落（書籍推銷、"Effective ... updated" 這類頁面更新註記，
#       函式名稱沿用 promo），給三個 hook 共用，避免規則各改各的：
#       - setup-problem.py   建檔時自動刪掉明確的推銷段落（drop_promo_blocks）
#       - check-setup.py     建檔驗收時，若還殘留推銷內容就擋下（find_promo_lines）
#       - check-problem-format.py  Claude 寫入 problem.md 後，若出現推銷內容就擋下（find_promo_lines）
# 判斷規則：
#   - 命中 PROMO_RE：書名 "Ace the Data Science Interview"、amzn.to / amazon.com 連結，
#     或以 "Effective" 開頭且含 updated / revised 的更新註記（以及以「自…起」開頭、含「更新/修訂」的翻譯）。
#   - 自動刪除只針對「單行、不超過 PROMO_MAX_LEN 字元、不是表格/標題/程式碼」的段落；
#     更長或多行的段落可能夾著題目內容，script 不敢硬砍，交給 hook 擋下後由 Claude 手動只刪推銷句。
# ============================================================
import re

PROMO_RE = re.compile(
    r"Ace the Data Science Interview|amzn\.to|amazon\.com"          # 書籍推銷
    r"|^\s*_*Effective\b[^\n]*\b(updated|revised)\b"                 # 英文的更新註記：_Effective April 11th 2023, ... were updated ..._
    r"|^\s*_*自\s*[^\n]{0,30}起[^\n]*(更新|修訂)",                   # 其中文翻譯：_自 2023 年 4 月 11 日起, ... 已更新 ..._
    re.IGNORECASE)
PROMO_MAX_LEN = 250
NOT_PROSE = ("|", "#", "```")


def is_promo_block(block):
    """block：一段連續非空白行（list[str]）。是否為可以安全整段刪除的推銷段落。"""
    if len(block) != 1:
        return False
    line = block[0].strip()
    return len(line) <= PROMO_MAX_LEN and not line.startswith(NOT_PROSE) and bool(PROMO_RE.search(line))


def drop_promo_blocks(lines):
    """刪掉可以安全整段刪除的推銷段落（連同其後的空行）。回傳 (新的 lines, 刪除段數)。"""
    out, removed, i, n = [], 0, 0, len(lines)
    while i < n:
        if not lines[i].strip():
            out.append(lines[i])
            i += 1
            continue
        j = i
        while j < n and lines[j].strip():
            j += 1
        if is_promo_block(lines[i:j]):
            removed += 1
            while j < n and not lines[j].strip():
                j += 1
        else:
            out.extend(lines[i:j])
        i = j
    return out, removed


def find_promo_lines(text):
    """回傳還殘留推銷內容的行：[(行號, 前 50 字)]。表格列與程式碼區塊也算，因為題目內容不該有書籍連結。"""
    return [(no, line.strip()[:50]) for no, line in enumerate(text.splitlines(), 1) if PROMO_RE.search(line)]
