# 實作計畫書：OiiOii 自動簽到助手 (OiiOii Auto-Sign)

## 1. 環境建置與專案初始化
- [ ] **初始化 Python 環境**
    - 使用 `uv` 初始化專案 (`uv init`)。
    - 建立虛擬環境 `.venv`。
    - 安裝核心依賴：`pyside6`, `playwright`.
    - 安裝 Playwright 瀏覽器執行檔 (`playwright install chromium`).
- [ ] **建立專案結構**
    - 建立 `accounts/` (存放帳號設定檔)。
    - 建立 `logs/` (存放日誌檔)。
    - 建立 `src/` (原始碼目錄)。
        - `src/model/` (資料模型)。
        - `src/service/` (業務邏輯與自動化)。
        - `src/ui/` (圖形介面)。
        - `src/utils/` (工具函式)。
    - 建立 `main.py` (程式入口)。

## 2. 核心邏輯開發 (Backend)
- [ ] **日誌系統 (Logger)**
    - 實作 `src/utils/logger.py`，支援輸出到檔案 (`logs/app.log`) 與 GUI 訊號。
- [ ] **資料模型 (Model)**
    - 定義 `Account` 類別 (包含 ID, 檔案路徑, Cookie, 狀態, 積分, 上次執行時間)。
- [ ] **帳號管理服務 (Account Service)**
    - 實作 `src/service/account_manager.py`。
    - 功能：掃描 `accounts/` 資料夾，讀取 txt/json 檔案，解析 Cookie。
    - 實作 Cookie 格式清理 (Trim, JSON 解析)。
- [ ] **瀏覽器自動化服務 (Browser Service)**
    - 實作 `src/service/browser_task.py`。
    - 使用 Playwright 啟動 Browser Context。
    - 實作核心流程：注入 Cookie -> 進入首頁 -> 檢查登入狀態 -> 點擊簽到 -> 讀取積分。
    - 處理例外狀況 (Cookie 失效, 元素未找到)。

## 3. 圖形介面開發 (GUI)
- [ ] **主視窗 (Main Window)**
    - 實作 `src/ui/main_window.py`。
    - 版面配置：左側/上方為控制按鈕與列表，下方/右側為日誌視窗。
- [ ] **帳號列表元件 (Account List)**
    - 實作 `QTableWidget` 或 `QListView` 顯示帳號資訊 (名稱, 狀態, 積分, 時間)。
- [ ] **操作控制區**
    - 實作「重新載入」、「開始所有任務」、「單一執行」按鈕。
    - 實作「每日定時執行」Checkbox 與時間選擇器。
- [ ] **日誌顯示元件**
    - 實作日誌輸出視窗，接收 Logger 的訊號並顯示。

## 4. 整合與執行緒管理 Setup
- [ ] **多執行緒整合**
    - 使用 `QThread` 或 `QRunnable` 封裝 Playwright 任務，避免 GUI 卡頓。
    - 實作任務佇列 (Queue) 以達成「序列執行」(NFR-02) 要求。
    - 連結 GUI 按鈕訊號至後端服務。

## 5. 打包與發布
- [ ] **PyInstaller 設定**
    - 撰寫 `build.spec` 或使用命令列參數打包。
    - 處理 Playwright 瀏覽器二進制檔案的依賴問題 (通常需使用者自行安裝或包入)。

## 6. 排程功能 (選用/進階)
- [ ] 實作簡易定時器，在指定時間觸發「開始所有任務」。
