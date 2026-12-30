# 資料模型：原始資料（Landing）

產生器每天在 `data/landing/YYYY-MM-DD/` 產出 5 個 CSV，模擬測試機與 MES 每日拋轉的檔案。
本文件說明各檔的粒度、欄位與關聯，作為後續 Bronze／Silver／Gold 建模的依據。

## 檔案總覽

| 檔案 | 粒度（一列代表） | 每日筆數 | 自然鍵 |
|---|---|---|---|
| `lots.csv` | 一批晶圓 | 4 | `lot_id` |
| `products.csv` | 一個產品（當日主檔快照） | 2 | `product_code` |
| `wafer_test.csv` | 一顆晶粒的 CP 測試結果 | 約 27,650 | `lot_id` + `wafer_no` + `die_x` + `die_y` |
| `wafer_param.csv` | 一片晶圓的一個量測項目 | 100 | `lot_id` + `wafer_no` + `param_name` |
| `tester_events.csv` | 一台測試機的一段狀態 | 約 4–8 | `tester_id` + `start_ts` |

## 欄位說明

### lots.csv

| 欄位 | 型別 | 說明 |
|---|---|---|
| `lot_id` | 字串 | 批號，格式 `L` + 年月日 + 序號，例如 `L27010100` |
| `product_code` | 字串 | 產品代碼，對應 `products.csv` |
| `start_date` | 日期 | 批次開始日 |

### products.csv

| 欄位 | 型別 | 說明 |
|---|---|---|
| `product_code` | 字串 | `D4-8G`、`D5-16G` |
| `density` | 字串 | 容量，例如 `8Gb` |
| `test_program` | 字串 | 測試程式版本 |
| `target_yield` | 小數 | 目標良率，0–1 |

每日提供完整快照。第 4 天起 `D5-16G` 的測試程式由 `TP-D5-v1` 改為 `TP-D5-v2`，目標良率由 0.85 改為 0.87，Gold 層以 SCD2 保留歷史版本。

### wafer_test.csv

| 欄位 | 型別 | 說明 |
|---|---|---|
| `lot_id` | 字串 | 批號 |
| `wafer_no` | 整數 | 晶圓序號，1–25 |
| `die_x`、`die_y` | 整數 | 晶粒座標，0–19 |
| `bin_code` | 整數 | 1 良品、3 漏電、5 時序、7 功能失效 |
| `tester_id` | 字串 | 測試機，`T01`–`T03` |
| `test_program` | 字串 | 測試當下使用的程式版本 |
| `test_ts` | 時間 | 該片晶圓的測試時間 |

### wafer_param.csv

| 欄位 | 型別 | 說明 |
|---|---|---|
| `lot_id`、`wafer_no` | 字串、整數 | 對應到晶圓 |
| `param_name` | 字串 | 量測項目，目前只有 `IDD_mA` |
| `value` | 小數 | 量測值（mA） |
| `tester_id` | 字串 | 測試機 |
| `test_ts` | 時間 | 量測時間 |

### tester_events.csv

| 欄位 | 型別 | 說明 |
|---|---|---|
| `tester_id` | 字串 | 測試機 |
| `state` | 字串 | `RUN` 運轉、`DOWN` 停機 |
| `start_ts`、`end_ts` | 時間 | 狀態起訖時間 |

## 關聯

- `wafer_test.lot_id`、`wafer_param.lot_id` → `lots.lot_id`
- `lots.product_code` → `products.product_code`
- `wafer_test.tester_id`、`wafer_param.tester_id` → `tester_events.tester_id`

## 刻意埋入的資料問題

| 問題 | 每日數量 | 處理方式（階段 3） |
|---|---|---|
| 整列重複 | 50 筆 | 依自然鍵去重 |
| `bin_code` 空白 | 10 筆 | 移至隔離區 |
| `die_x` = 99（超出範圍） | 5 筆 | 移至隔離區 |
| 主檔變更（第 4 天） | — | SCD2 |
| 測試機 T03 的 IDD 自第 5 天起逐日上升 | — | SPC 管制圖偵測 |

## 簡化假設

為控制資料量與範圍，本專案與實務有以下差異：

- 每天只模擬 4 批；實際晶圓廠每天測試的批數是數十到上百批。
- 每片晶圓 276 顆晶粒；實際 12 吋 DRAM 晶圓約一千顆以上。
- IDD 以每片晶圓一個代表值記錄；實務上通常逐顆晶粒量測。
- 一批晶圓只由一台測試機測完，不跨機台。
- 理想測試時間假設每片 4 分鐘；實務上取自標準工時主檔，依產品與機台而異。
- 只模擬 CP 測試，不含前段製程與封裝後的最終測試（FT）。