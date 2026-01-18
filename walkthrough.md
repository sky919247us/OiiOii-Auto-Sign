# OiiOii 自動簽到助手 - 開發者導覽 (Walkthrough)

## 1. 專案架構概觀

本專案採用分層架構設計，以確保程式碼的可維護性與擴充性：

```
OiiOii Auto-Sign/
├── accounts/          # 存放使用者帳號設定檔 (.txt / .json)
├── logs/              # 存放執行日誌與錯誤截圖
├── src/
│   ├── model/         # 資料模型 (Account)
│   ├── service/       # 業務邏輯 (AccountManager, BrowserTask)
│   ├── ui/            # 圖形介面 (MainWindow, WorkerThread)
│   └── utils/         # 工具函式 (Logger)
├── main.py            # 程式入口點
├── build_app.bat      # 打包腳本
└── pyproject.toml     # 專案依賴設定 (uv)
```

## 2. 核心模組說明

### 2.1 帳號管理 (`src/service/account_manager.py`)
- 負責掃描 `accounts/` 目錄。
- 自動解析 `.txt` (純 Cookie 字串) 與 `.json` 格式。
- 將檔案轉換為 `Account` 物件供後端使用。

### 2.2 瀏覽器自動化 (`src/service/browser_task.py`)
- 使用 **Playwright** 進行網頁操作。
- `parse_cookie_string`: 解析 F12 格式的 Cookie 為 Playwright 字典格式。
- `run_sign_in_task`:
    1. 啟動隔離的 Browser Context。
    2. 注入 Cookie 並導航至 `oiioii.ai`。
    3. 嘗試點擊簽到按鈕 (Selector 需視網頁變動調整)。
    4. 截取積分資訊。
    5. 遇到錯誤時自動截圖至 `logs/`。

### 2.3 圖形介面 (`src/ui/main_window.py`)
- 使用 **PySide6 (Qt)** 建構。
- **WorkerThread**: 將自動化任務放入背景執行緒，避免介面凍結。
- 透過 Signal/Slot 機制即時更新表格狀態與日誌視窗。

## 3. 下一步優化建議 (Next Steps)

1. **Selector 精確化**：
   - 目前 `browser_task.py` 使用模糊搜尋 (`get_by_text`) 定位按鈕。建議取得實際網頁的 CSS Selector (例如 `#daily-checkin-btn`) 進行替換以提高穩定度。

2. **User-Agent 管理**：
   - 可在 `BrowserTask` 中加入隨機 User-Agent 機制，降低被偵測風險。

3. **Proxy 支援**：
   - 架構已預留擴充空間，可在 `Account` 模型中加入 proxy 欄位，並在 `playwright.launch` 時傳入。

## 4. 打包與發布

雙擊 `build_app.bat` 即可透過 PyInstaller 產生執行檔。產物將位於 `dist/OiiOiiAutoSign/` 資料夾中。
