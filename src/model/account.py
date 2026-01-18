import json
from dataclasses import dataclass
from typing import Optional

@dataclass
class Account:
    """
    帳號資料模型
    
    Attributes:
        id (str): 帳號識別符 (通常為檔名)
        file_path (str): 設定檔路徑
        cookie (str): 登入用的 Cookie 字串
        token (str): 登入用的 Bearer Token (若有)
        status (str): 目前狀態 (等待中, 執行中, 成功, 失敗)
        points (str): 目前積分
        last_run (str): 上次執行時間
        message (str): 額外訊息 (如錯誤原因)
    """
    id: str
    file_path: str
    cookie: str
    token: str = ""  # 新增 Token 欄位
    status: str = "等待中"
    points: str = "--"
    last_run: str = "--"
    message: str = ""

    @staticmethod
    def from_file(file_path: str) -> Optional['Account']:
        """從檔案讀取並建立 Account 物件"""
        import os
        
        if not os.path.exists(file_path):
            return None
        
        filename = os.path.basename(file_path)
        # 去除副檔名作為 ID
        account_id = os.path.splitext(filename)[0]
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                
            cookie_val = ""
            token_val = ""
            
            # 嘗試解析 JSON
            try:
                data = json.loads(content)
                if isinstance(data, dict):
                    # Case 1: 標準設定檔格式 {"cookie": "...", "token": "..."}
                    if "cookie" in data or "token" in data:
                        cookie_val = data.get("cookie", "")
                        token_val = data.get("token", "")
                    # Case 2: 直接貼上 Supabase LocalStorage JSON {"access_token": "...", ...}
                    elif "access_token" in data:
                        token_val = content # 保存原始完整的 JSON 字串
            except json.JSONDecodeError:
                # 純文字格式：判斷是 Cookie 還是 Token
                # 邏輯修正：只要包含分號 ; 且包含等號 =，就優先視為 Cookie
                # 只有在非常像 Token (eyJh 開頭且無分號) 時才當作 Token
                if (";" in content and "=" in content) or content.lower().startswith("cookie:"):
                    cookie_val = content
                elif content.startswith("eyJh") or "Bearer " in content or content.startswith("{"):
                    token_val = content.replace("Bearer ", "").strip()
                else:
                    # 預設當作 Cookie
                    cookie_val = content
            
            # 兩者皆空則無效
            if not cookie_val and not token_val:
                return None
                
            return Account(id=account_id, file_path=file_path, cookie=cookie_val, token=token_val)
            
        except Exception as e:
            print(f"Error reading account file {file_path}: {e}")
            return None
