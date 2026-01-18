# OiiOii 自動簽到助手 (OiiOii Auto-Sign)

這是一個協助使用者自動每日簽到 oiioii.ai 並獲取積分的桌面工具。

## 功能特色
- **多帳號管理**：透過 `accounts/` 資料夾管理多個帳號。
- **自動化簽到**：一鍵執行或每日定時簽到。
- **積分追蹤**：自動擷取並顯示當前積分。
- **圖形介面**：簡單直觀的操作面板。
- **隱私安全**：Cookie 僅存於本地端，不進行任何外部傳輸 (除了與 oiioii.ai 通訊)。

## 安裝與執行 (開發模式)

### 前置需求
- Python 3.10+
- `uv` (Python 套件管理工具)

### 執行步驟
1. 建立虛擬環境並安裝套件：
   ```bash
   uv sync
   # 或是手動安裝
   # uv add pyside6 playwright
   # uv run playwright install chromium
   ```
2. 啟動軟體：
   ```bash
   uv run main.py
   ```

## 如何新增帳號 (Token 模式 - 推薦)

由於 Cookie 時效較短，建議使用 **Token** 進行登入，有效期限通常可達數週。

1. **登入網站**：使用您的瀏覽器登入 [oiioii.ai](https://www.oiioii.ai)。
2. **開啟開發者工具**：按下 `F12` (或右鍵 > 檢查)。
3. **前往存儲頁面**：
   - 點擊上方標籤列的 `Application` (應用程式) 或 `Storage` (存儲)。
   - 在左側選單展開 `Local Storage` (本機儲存空間)。
   - 點擊 `https://www.oiioii.ai`。
4. **取得 Token**：
   - 在右側列表中尋找 Key 為 **`sb-spb-auth-token`** 或 **`supabase.auth.token`** 的項目。
   - **複製 Value**：點擊該行 Value 欄位，確保複製**完整的內容** (通常是以 `{"access_token":...` 開頭的一長串 JSON 字串)。
5. **建立設定檔**：
   - 在本軟體的 `accounts/` 資料夾下建立一個文字檔 (例如 `+1.txt`)。
   - 在檔案開頭加上前綴 `token:`，然後貼上剛剛複製的內容。
   
   **格式範例**：
   ```text
   token:{"access_token":"eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...","refresh_token":"..."}
   ```
6. **載入設定**：在軟體中點擊「重新載入設定」即可看到該帳號。

*(註：原本的 Cookie 複製方式仍然支援，但建議優先使用 Token)*

## 疑難排解
- **找不到簽到按鈕**：可能是網站改版，請查看 `logs/` 資料夾下的截圖確認當前畫面。
- **無法執行**：請確保已安裝 Playwright 的瀏覽器二進制檔 (`uv run playwright install chromium`)。

## 授權
MIT License
