import os
import glob
from typing import List
from src.model.account import Account
from src.utils.logger import logger

class AccountManager:
    """
    負責掃描與管理帳號檔案的服務
    """
    def __init__(self, accounts_dir: str = "accounts"):
        self.accounts_dir = accounts_dir
        self._ensure_dir()

    def _ensure_dir(self):
        """確保帳號資料夾存在"""
        if not os.path.exists(self.accounts_dir):
            os.makedirs(self.accounts_dir)
            logger.info(f"已建立帳號資料夾: {self.accounts_dir}")

    def load_accounts(self) -> List[Account]:
        """
        掃描資料夾並回傳所有有效帳號
        """
        accounts = []
        # 支援 .txt 與 .json
        patterns = [os.path.join(self.accounts_dir, "*.txt"), os.path.join(self.accounts_dir, "*.json")]
        files = []
        for p in patterns:
            files.extend(glob.glob(p))
            
        logger.info(f"掃描到 {len(files)} 個設定檔")
        
        for f in files:
            # 排除 README 檔案
            if os.path.basename(f).lower().startswith("readme"):
                continue
                
            acc = Account.from_file(f)
            if acc:
                accounts.append(acc)
            else:
                logger.warning(f"無法讀取或解析檔案: {f}")
                
        return accounts
