from playwright.sync_api import sync_playwright, Page
from src.model.account import Account
from src.utils.logger import logger
import time
import json
import re

def parse_cookie_string(cookie_str: str, url: str) -> list[dict]:
    """
    解析 F12 複製的 Cookie 字串，並強制綁定到指定 URL
    """
    cookies = []
    if not cookie_str:
        return cookies
    
    # 清理前綴
    if cookie_str.lower().startswith("cookie:"):
        cookie_str = cookie_str.split(":", 1)[1]
    
    # 忽略無效 Key
    IGNORED_KEYS = {
        'domain', 'path', 'expires', 'max-age', 'httponly', 'secure', 'samesite', 'priority'
    }

    parts = cookie_str.split(';')
    for part in parts:
        if '=' in part:
            name, value = part.strip().split('=', 1)
            name = name.strip()
            value = value.strip()
            
            if name.lower() in IGNORED_KEYS:
                continue
            if not name:
                continue
            
            # 最簡單的 Playwright 格式：僅 Name, Value, URL
            cookie = {
                'name': name,
                'value': value,
                'url': url
            }
            cookies.append(cookie)
    return cookies

def run_sign_in_task(account: Account, headless: bool = True) -> tuple[bool, str, str]:
    """
    執行自動簽到流程
    Returns: (is_success, points, message)
    """
    logger.info(f"[{account.id}] 開始執行任務...")
    
    # Check what we are using
    if account.cookie:
        logger.info(f"[{account.id}] 使用 Cookie 模式進行驗證")
    elif account.token:
        logger.info(f"[{account.id}] 使用 Token 模式進行驗證")
    
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=headless, args=["--disable-blink-features=AutomationControlled"])
            context = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            
            target_url = "https://www.oiioii.ai"
            
            # 策略：優先注入 Cookie
            if account.cookie:
                cookies = parse_cookie_string(account.cookie, target_url)
                if cookies:
                    logger.info(f"[{account.id}] 解析出 {len(cookies)} 個 Cookies，準備注入...")
                    success_count = 0
                    for c in cookies:
                        try:
                            # Log object for debug
                            # logger.info(f"Injecting: {c['name']}")
                            context.add_cookies([c])
                            success_count += 1
                        except Exception as e:
                            logger.warning(f"Cookie {c['name']} 注入失敗: {e}")
                    
                    logger.info(f"[{account.id}] 成功注入 {success_count}/{len(cookies)} 個 Cookies")
            
            # 1. 設定網路監聽 (Network Sniffer)
            # 因為 UI 使用 Rolling Number (捲動數字)，無法直接讀取 DOM，
            # 我們改為攔截後端 API 回傳的 JSON 封包來取得準確積分。
            network_points = []
            
            def handle_response(response):
                try:
                    # 只處理 JSON 類型的回應
                    if "application/json" in response.headers.get("content-type", ""):
                        # 移除 URL 過濾，因為有些 API 路徑可能很隱晦
                        # if any(k in url for k in ["trpc", "user", "profile", "account", "wallet"]):
                        try:
                            data = response.json()
                            # 遞迴搜尋 JSON 裡的 points 欄位
                            def find_points(obj):
                                if isinstance(obj, dict):
                                    for k, v in obj.items():
                                        # 常見的積分欄位名稱
                                        # 移除 "amount", "credit" 避免抓到購買方案的數值 (如 2000, 1000)
                                        if k in ["points", "balance", "totalPoints", "currentPoints"] and isinstance(v, (int, float, str)):
                                            # 簡單過濾：積分通常大於 0
                                            try:
                                                val = int(v) if isinstance(v, int) else int(str(v).replace(",", ""))
                                                if val > 0 and val < 10000000:
                                                    network_points.append(str(val))
                                                    # logger.info(f"從 API ({k}) 攔截到積分: {val}")
                                            except: pass
                                        
                                        # 遞迴
                                        find_points(v)
                                        
                                        # 特別處理 trpc 結構 (result -> data -> json -> ...)
                                        if k == "result" and isinstance(v, dict):
                                            find_points(v)
                                            
                                elif isinstance(obj, list):
                                    for item in obj:
                                        find_points(item)
                                        
                            find_points(data)
                        except: pass
                except: pass

            page = context.new_page()
            page.on("response", handle_response)
            
            # 2. 前往網站 (使用 www)
            base_url = "https://www.oiioii.ai"
            logger.info(f"[{account.id}] 前往 {base_url} ...")
            page.goto(base_url, timeout=60000)
            page.wait_for_load_state("networkidle")

            # 2. 如果有 Token，嘗試注入 LocalStorage 並重新整理
            metadata_points = None
            if account.token:
                logger.info(f"[{account.id}] 偵測到 Token，長度: {len(account.token)}")
                token_val = account.token.strip()
                
                # 從 Token 解析可能的 User ID 與 積分 (簡單的 JWT 解碼或字串查找)
                if "points" in token_val:
                    # 嘗試從 token raw data 找
                    try:
                        t_json = json.loads(token_val)
                        if "user" in t_json and "points" in t_json["user"]:
                             metadata_points = str(t_json["user"]["points"])
                             logger.info(f"[{account.id}] 從 Token Metadata 讀取到積分: {metadata_points}")
                    except: pass
                
                # 如果是 JSON 格式的 Token (通常從 LocalStorage 複製出來的)
                # 可能是 {"access_token": "...", ...}
                # 我們需要取出 access_token 的部分
                real_token_val = token_val
                if token_val.startswith("{"):
                    try:
                        tk_json = json.loads(token_val)
                        # 如果有 access_token，這才通常是需要放到 localStorage 的值 (或者是整包放進去)
                        # 根據使用者指引，他是複製 sb-spb-auth-token 的值 (JSON)
                        # 所以我們應該把整個 JSON 塞進去 sb-spb-auth-token
                        
                        # 但也要防呆：如果使用者只複製了 access_token 字串？
                        if "access_token" in tk_json:
                             # 這裡不做縮減，直接信任使用者給的內容就是 Key 對應的 Value
                             pass
                    except: pass

                # 注入 Token
                logger.info(f"[{account.id}] 正在注入 LocalStorage (Target: www)...")
                
                # 注意：這裡我們把使用者提供的 token_val 直接設為 localStorage 的 sb-spb-auth-token
                # 不管它是不是 JSON，因為使用者是從 F12 Application Tab 複製的 Value
                
                js_script = """(t) => {
                    localStorage.setItem('sb-spb-auth-token', t);
                    // 同時設置可能的備用 Key
                    localStorage.setItem('supabase.auth.token', t);
                }"""
                page.evaluate(js_script, token_val)
                logger.info(f"[{account.id}] Token 注入完成，重新整理頁面...")
                page.reload()
                page.wait_for_load_state("networkidle")
                time.sleep(5) # 等待重新整理後的狀態加載

            # 3. 檢查是否有登入成功
            logger.info(f"[{account.id}] 正在檢查登入狀態...")
            
            # 使用更寬鬆的條件 (是否有找到 'Login' 按鈕)
            # 獲取頁面上的文字以供偵錯
            try:
                buttons = page.locator("button, a.btn, div[role='button']").all_inner_texts()
                logger.info(f"[{account.id}] 頁面上的按鈕/連結文字: {buttons[:10]}...") 
            except: pass

            # 登入按鈕偵測
            login_selectors = [
                "button:has-text('登录')", "a:has-text('登录')", "div:has-text('登录')",
                "button:has-text('登錄')", "a:has-text('登錄')",
                "button:has-text('Sign in')", "a:has-text('Sign in')",
                "button:has-text('Login')", "a:has-text('Login')"
            ]
            
            # ==========================================
            # 增強版登入檢查
            # ==========================================
            
            # 1. 正面檢查 (Positive Check)：是否有 "已登入" 的特徵
            # 有時候登入按鈕可能藏在 Mobile Menu 裡被誤判，所以優先看有沒有使用者頭像或特定功能
            user_selectors = [
                "text=我的角色", "text=我的项目", "text=My Characters", "text=My Projects",
                "button:has-text('退出登录')", "div:has-text('退出登录')", 
                "div[class*='Avatar']", "img[alt*='avatar']"
            ]
            
            is_logged_in = False
            for sel in user_selectors:
                if page.locator(sel).first.is_visible():
                    logger.info(f"[{account.id}] 發現使用者元素 ({sel})，判定為已登入！")
                    is_logged_in = True
                    break
            
            # 2. 負面檢查 (Negative Check)：如果正面檢查沒過，才看有沒有登入按鈕
            is_login_visible = False
            if not is_logged_in:
                for sel in login_selectors:
                    if page.locator(sel).first.is_visible():
                         logger.warning(f"[{account.id}] 發現登入按鈕: {sel}")
                         is_login_visible = True
                         break
            
            # 3. 如果判定為未登入，給予一次重新整理的機會 (Re-check)
            if not is_logged_in and is_login_visible:
                logger.warning(f"[{account.id}] 初次判定未登入，嘗試重新整理頁面 (LocalStorage Race Condition Fix)...")
                page.reload()
                page.wait_for_load_state("networkidle")
                time.sleep(5)
                
                # 再檢查一次正面特徵
                for sel in user_selectors:
                    if page.locator(sel).first.is_visible():
                        logger.info(f"[{account.id}] 重新整理後發現使用者元素，判定為已登入！")
                        is_logged_in = True
                        is_login_visible = False
                        break
                
                # 如果還是沒過，再檢查一次負面特徵
                if not is_logged_in:
                    is_login_visible = False # Reset to check again
                    for sel in login_selectors:
                        if page.locator(sel).first.is_visible():
                             is_login_visible = True
                             break
            
            # 4. 最終判定
            if not is_logged_in and is_login_visible:
                logger.warning(f"[{account.id}] 警告：最終判定為未登入狀態。")
                page.screenshot(path=f"logs/{account.id}_not_logged_in.png")
                return False, "--", "Token 失效或未登入"
            
            logger.info(f"[{account.id}] 登入檢查通過 (或無明顯登入按鈕)")
            
            # 初始化變數
            current_points = "未知"
            msg = "執行完成"
            found_menu = False
            
            # 嘗試尋找並點擊 Header 上的積分按鈕
            logger.info(f"[{account.id}] 嘗試尋找右上角積分按鈕...")
            
            header_candidates = page.locator("header button, header div[role='button']").all()
            
            points_btn = None
            for btn in header_candidates:
                if not btn.is_visible():
                    continue
                txt = btn.inner_text()
                
                # logger.info(f"[{account.id}] Header 按鈕: {txt}")
                
                # 排除明顯不是的
                if "我的角色" in txt or "首页" in txt or "登录" in txt:
                    continue
                    
                if("\n" in txt and len(txt) > 20 and "0" in txt and "9" in txt) or ("," in txt and any(c.isdigit() for c in txt)):
                    points_btn = btn
                    logger.info(f"[{account.id}] 鎖定積分按鈕")
                    break
            
            if points_btn:
                # Retry logic for menu
                for attempt in range(1, 4):
                    logger.info(f"[{account.id}] 點擊積分按鈕 (第 {attempt} 次嘗試)...")
                    try:
                        points_btn.click(force=True, timeout=3000)
                    except:
                        try: points_btn.dispatch_event("click")
                        except: pass
                    
                    time.sleep(2)
                    
                    # Check opening
                    is_opened = False
                    for sel in ["text=每日免费奖励", "text=每日免費獎勵", "text=Daily Free Reward"]:
                        if page.locator(sel).first.is_visible():
                            is_opened = True
                            break
                    if is_opened:
                        break
                    logger.warning(f"[{account.id}] 選單未偵測到開啟，重試中...")
            else:
                logger.warning(f"[{account.id}] 未找到明確的積分按鈕，嘗試直接尋找...")

            # 檢查是否出現簽到選項
            reward_text_selectors = ["text=每日免费奖励", "text=每日免費獎勵", "text=Daily Free Reward"]
            menu_visible = False
            
            # 優先使用從 UI 抓到的，若無則使用 Token Metadata
            current_points = metadata_points if metadata_points else "未知"
            
            # Network Sniffer 結果優先權最高
            # 等待一下確保封包都收到了 (如果頁面載入完成通常都收到了)
            if network_points:
                # 取出現次數最多的或者數值最大的
                # 這裡假設最大值通常是總積分
                try:
                    valid_net_points = sorted([int(p) for p in network_points], reverse=True)
                    if valid_net_points:
                        current_points = "{:,}".format(valid_net_points[0]) # 轉回千分位字串
                        logger.info(f"[{account.id}] 成功從 API 攔截到積分: {current_points} (原始數據: {valid_net_points})")
                except: pass

            for sel in reward_text_selectors:
                try:
                    if page.locator(sel).first.is_visible():
                        logger.info(f"[{account.id}] 成功偵測到積分選單: {sel}")
                        menu_visible = True
                        
                        # ==========================================
                        # 新增：嘗試讀取目前積分
                        # ==========================================
                        
                        
                        # ==========================================
                        # 策略: 透過「每日免费奖励」按鈕往上找父容器 (Popup)，分析整塊文字
                        # ==========================================
                        try:
                            # 取得該元素的父層 (往上抓 4 層，通常足以涵蓋整個 Popup)
                            # 我們不能保證 class name，所以用層級遍歷
                            anchor_el = page.locator(sel).first
                            popup_text = ""
                            
                            # 嘗試往上找幾層，直到找到包含 "余额" 或數量的區塊
                            current_el = anchor_el
                            found_balance_text = False
                            
                            for i in range(5): # 最多往上找 5 層
                                current_el = current_el.locator("..")
                                try:
                                    txt = current_el.inner_text()
                                    if "余额" in txt or "Points" in txt or "积分" in txt:
                                        popup_text = txt
                                        found_balance_text = True
                                        break
                                except: pass
                            
                            if not found_balance_text:
                                # 如果找不到關鍵字，就直接拿第 4 層 (通常是 Popup Root)
                                try:
                                    popup_text = anchor_el.locator("xpath=../../../../..").inner_text()
                                except:
                                    # Fallback to body scan if structure is shallow
                                    popup_text = page.locator("body").inner_text()

                            # logger.info(f"[{account.id}] [除錯] 選單上下文提取:\n---\n{popup_text[:200].replace(chr(10), ' ')}\n---")
                            
                            # 針對上下文進行分析
                            candidates = []
                            
                            # 1. 關鍵字匹配 (e.g. "1,050 余额")
                            # 修改 Regex: 強制要求至少 2 位數 OR 有逗號，避免抓到 Rolling Number 的殘影 (例如 "9")
                            m_key = re.search(r"(\d{1,3}(?:,\d{3})+|\d{2,})\s*(?:余额|积分|Points)", popup_text)
                            if m_key:
                                val = m_key.group(1)
                                logger.info(f"[{account.id}] 匹配到關鍵字積分: {val}")
                                candidates.append(val)
                                
                            # 2. 千分位匹配 (e.g. 1,050)
                            m_comma = re.findall(r"(\d{1,3}(?:,\d{3})+)", popup_text)
                            candidates.extend(m_comma)
                            
                            # 3. 如果 Popup 裡有純數字 (例如Header 1050)
                            # 只搜尋 popup_text 裡的純數字，排除年份
                            m_digits = re.findall(r"\b(\d{3,})\b", popup_text)
                            for d in m_digits:
                                if 10 < int(d) < 1000000 and "202" not in d: # 簡單過濾年份 2024/2025
                                    candidates.append(d)

                            if candidates:
                                # 優先順序: 
                                # 1. 有逗號的 (格式最像)
                                # 2. 數值最大的
                                
                                # 移除逗號後轉數字比較
                                def parse_val(v):
                                    return int(str(v).replace(",", ""))
                                    
                                # 過濾無效值
                                valid_candidates = [c for c in candidates if parse_val(c) > 0]
                                
                                if valid_candidates:
                                    # 優先找原本就有逗號的
                                    comma_style = [c for c in valid_candidates if "," in c]
                                    if comma_style:
                                        current_points = comma_style[0] # 取第一個
                                    else:
                                        # 否則取最大值
                                        current_points = max(valid_candidates, key=parse_val)
                                        
                                    logger.info(f"[{account.id}] 最終判定積分: {current_points}")
                        
                        except Exception as e:
                            logger.warning(f"[{account.id}] 積分提取發生異常: {e}")

                            # Fallback logic
                            if current_points == "未知" and points_btn:
                                try:
                                    if points_btn.is_visible():
                                         txt = points_btn.inner_text()
                                         # 簡單過濾換行
                                         if "," in txt or txt.isdigit():
                                             clean_txt = "".join([c for c in txt if c.isdigit() or c == ","])
                                             current_points = clean_txt
                                except: pass
                        
                        # Find claim button
                        # 通常是 "+50" 或 "Claim"
                        try: 
                            # 1. 找含有 +50 的按鈕
                            claim_btn = page.locator("button").filter(has_text="+").filter(has_text="50").first
                            if not claim_btn.is_visible():
                                claim_btn = page.locator("div[role='button']").filter(has_text="+ 50").first
                            
                            if claim_btn.is_visible():
                                logger.info(f"[{account.id}] 找到簽到按鈕 (文字: + 50)，點擊中...")
                                claim_btn.click()
                                msg = "簽到請求已發送！"
                            else:
                                # 檢查是否已簽到
                                if "明天" in page.content() or "Tomorrow" in page.content():
                                    msg = "今日已簽到"
                                    # logger.info(f"[{account.id}] 今日似乎已簽到")
                                else:
                                    msg = "未找到簽到按鈕"
                                    # logger.warning(f"[{account.id}] 找不到 +50 按鈕")
                                    # page.screenshot(path=f"logs/{account.id}_no_claim_btn.png")
                        except Exception as e:
                            logger.warning(f"[{account.id}] 點擊簽到按鈕失敗: {e}")
                        
                        break # Found menu, break loop
                except: pass
            
            if not menu_visible:
                logger.warning(f"[{account.id}] 未能開啟積分選單或未找到獎勵項目。")
                
            # 截圖存證
            try:
                page.screenshot(path=f"logs/{account.id}_last_run.png")
                logger.info(f"[{account.id}] 已截圖至 logs/{account.id}_last_run.png")
            except: pass
            
            return True, str(current_points), msg

    except Exception as e:
        logger.error(f"[{account.id}] 發生錯誤: {e}")
        return False, "--", str(e)
