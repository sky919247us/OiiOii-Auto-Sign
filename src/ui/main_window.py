import sys
import datetime
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QPushButton, QTableWidget, QTableWidgetItem, 
    QHeaderView, QTextEdit, QLabel, QMessageBox, QCheckBox,
    QTimeEdit, QGroupBox, QFrame
)
from PySide6.QtCore import Qt, QThread, Signal, Slot, QTimer, QTime, QDate, QUrl
from PySide6.QtGui import QDesktopServices, QIcon

from src.service.account_manager import AccountManager
from src.service.browser_task import run_sign_in_task
from src.model.account import Account
from src.utils.logger import signaller, logger

class WorkerThread(QThread):
    """
    背景工作執行緒，負責依序執行簽到任務
    """
    progress_signal = Signal(str, str, str, str) # account_id, status, points, message
    finished_signal = Signal()
    
    def __init__(self, accounts: list[Account], headless: bool = True):
        super().__init__()
        self.accounts = accounts
        self.headless = headless
        self.is_running = True

    def run(self):
        logger.info(f"開始執行 {len(self.accounts)} 個任務 (Headless={self.headless})...")
        for acc in self.accounts:
            if not self.is_running:
                break
            
            # Update status to running
            self.progress_signal.emit(acc.id, "執行中...", acc.points, "正在啟動瀏覽器...")
            
            try:
                success, points, msg = run_sign_in_task(acc, self.headless)
                status = "成功" if success else "失敗"
                
                # 如果成功但沒抓到積分，顯示舊的或未知
                final_points = points if points != "--" else acc.points
                
                self.progress_signal.emit(acc.id, status, final_points, msg)
                
            except Exception as e:
                self.progress_signal.emit(acc.id, "錯誤", "--", str(e))
        
        logger.info("所有任務執行完畢")
        self.finished_signal.emit()

    def stop(self):
        self.is_running = False

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("OiiOii 自動簽到助手 v1.0")
        self.setWindowIcon(QIcon("OiiOii Auto-Sign.ico"))
        self.resize(1100, 750)
        
        self.account_manager = AccountManager()
        self.accounts: list[Account] = []
        self.worker: WorkerThread = None
        
        # Scheduler state
        self.last_scheduled_run_date = None
        self.scheduler_timer = QTimer(self)
        self.scheduler_timer.timeout.connect(self.check_schedule)
        self.scheduler_timer.start(1000) # Check every second
        
        self._init_ui()
        self._apply_styles() # Apply Dark Theme
        self._setup_logging()
        self.load_accounts()

    def _apply_styles(self):
        dark_stylesheet = """
        QMainWindow, QWidget {
            background-color: #2b2b2b;
            color: #ffffff;
            font-family: "Microsoft JhengHei UI", "Segoe UI", sans-serif;
            font-size: 10pt;
        }
        QGroupBox {
            border: 1px solid #4a4a4a;
            border-radius: 6px;
            margin-top: 12px;
            font-weight: bold;
            background-color: #333333;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            subcontrol-position: top left;
            padding: 0 5px;
            left: 10px;
            color: #cccccc;
        }
        QPushButton {
            background-color: #3c3c3c;
            border: 1px solid #555;
            border-radius: 4px;
            padding: 6px 12px;
            color: white;
            min-height: 25px;
        }
        QPushButton:hover {
            background-color: #505050;
            border-color: #777;
        }
        QPushButton:pressed {
            background-color: #252525;
        }
        /* Specific Button Colors */
        QPushButton#btn_start {
            background-color: #2e7d32;
            border-color: #2e7d32;
        }
        QPushButton#btn_start:hover {
            background-color: #388e3c;
            border-color: #4caf50;
        }
        QPushButton#btn_donate {
            background-color: #c62828;
            border-color: #c62828;
        }
        QPushButton#btn_donate:hover {
            background-color: #d32f2f;
            border-color: #ff5252;
        }
        QTableWidget {
            background-color: #1e1e1e;
            alternate-background-color: #2a2a2a;
            color: #e0e0e0;
            border: 1px solid #444;
            gridline-color: #333;
            border-radius: 4px;
        }
        QHeaderView::section {
            background-color: #333;
            color: white;
            padding: 6px;
            border: none;
            border-right: 1px solid #555;
            border-bottom: 1px solid #555;
            font-weight: bold;
        }
        QTableWidget::item {
            padding: 4px;
        }
        QTableWidget::item:selected {
            background-color: #3d5afe;
            color: white;
        }
        QCheckBox {
            spacing: 8px;
        }
        QCheckBox::indicator {
            width: 18px;
            height: 18px;
            border: 1px solid #666;
            background: #2b2b2b;
            border-radius: 3px;
        }
        QCheckBox::indicator:checked {
            background: #3d5afe;
            border-color: #3d5afe;
        }
        QTextEdit {
            background-color: #181818;
            color: #00e676;
            font-family: "Consolas", "Monospace";
            border: 1px solid #444;
            border-radius: 4px;
            selection-background-color: #3d5afe;
        }
        QTimeEdit {
            background-color: #333;
            border: 1px solid #555;
            padding: 4px;
            border-radius: 4px;
            min-width: 80px;
        }
        """
        self.setStyleSheet(dark_stylesheet)

    def _init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(20, 20, 20, 20)
        
        # --- Group 1: 控制面板 (Control Panel) ---
        group_control = QGroupBox("控制面板 / Control Panel")
        layout_control = QHBoxLayout(group_control)
        layout_control.setSpacing(15)
        layout_control.setContentsMargins(15, 25, 15, 15)
        
        # 左側功能區
        self.btn_load = QPushButton("📂 重新載入設定")
        self.btn_load.clicked.connect(self.load_accounts)
        
        self.btn_start_all = QPushButton("🚀 開始所有任務")
        self.btn_start_all.setObjectName("btn_start") # For CSS
        self.btn_start_all.clicked.connect(self.start_all_tasks)
        
        self.chk_headless = QCheckBox("隱藏瀏覽器 (Headless)")
        self.chk_headless.setChecked(True)
        
        layout_control.addWidget(self.btn_load)
        layout_control.addWidget(self.btn_start_all)
        layout_control.addWidget(self.chk_headless)
        layout_control.addStretch() # Spacer
        
        # 右側贊助
        self.btn_donate = QPushButton("☕ 請我喝杯咖啡 (Support)")
        self.btn_donate.setObjectName("btn_donate") # For CSS
        self.btn_donate.clicked.connect(lambda: QDesktopServices.openUrl(QUrl("https://ko-fi.com/guanda_ai_studio")))
        
        layout_control.addWidget(self.btn_donate)
        
        # --- Group 2: 排程設定 (Schedule) ---
        group_schedule = QGroupBox("自動排程 / Schedule")
        layout_schedule = QHBoxLayout(group_schedule)
        layout_schedule.setContentsMargins(15, 25, 15, 15)
        
        self.chk_schedule = QCheckBox("⏰ 啟用每日定時執行")
        self.time_edit = QTimeEdit()
        self.time_edit.setDisplayFormat("HH:mm")
        self.time_edit.setTime(QTime.currentTime().addSecs(60))
        
        layout_schedule.addWidget(self.chk_schedule)
        layout_schedule.addWidget(QLabel("設定時間:"))
        layout_schedule.addWidget(self.time_edit)
        layout_schedule.addStretch()
        
        # Add groups to main layout
        top_row = QHBoxLayout()
        top_row.addWidget(group_control, 3) # 比例 3
        top_row.addWidget(group_schedule, 2) # 比例 2
        main_layout.addLayout(top_row)
        
        # --- Group 3: 帳號列表 (Accounts) ---
        group_list = QGroupBox("帳號列表 / Accounts")
        layout_list = QVBoxLayout(group_list)
        layout_list.setContentsMargins(10, 25, 10, 10)
        
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["📋 帳號 (ID)", "📊 狀態", "💰 目前積分", "🕒 上次執行", "📝 訊息/日誌"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setAlternatingRowColors(True) # 開啟交替顏色
        self.table.verticalHeader().setVisible(False) # 隱藏左側行號
        self.table.setSelectionBehavior(QTableWidget.SelectRows) # 選取整行
        self.table.setEditTriggers(QTableWidget.NoEditTriggers) # 禁止編輯
        
        layout_list.addWidget(self.table)
        main_layout.addWidget(group_list, 2) # 佔比較高
        
        # --- Group 4: 系統日誌 (Logs) ---
        group_log = QGroupBox("執行紀錄 / System Logs")
        layout_log = QVBoxLayout(group_log)
        layout_log.setContentsMargins(10, 25, 10, 10)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        # Style is handled by global stylesheet now
        
        layout_log.addWidget(self.log_text)
        main_layout.addWidget(group_log, 1)

    def _setup_logging(self):
        # 連接 Logger 訊號
        signaller.log_signal.connect(self.append_log)

    @Slot(str)
    def append_log(self, msg):
        self.log_text.append(msg)
        # 自動捲動到底部
        sb = self.log_text.verticalScrollBar()
        sb.setValue(sb.maximum())

    def load_accounts(self):
        self.accounts = self.account_manager.load_accounts()
        self.table.setRowCount(len(self.accounts))
        
        for row, acc in enumerate(self.accounts):
            self.table.setItem(row, 0, QTableWidgetItem(acc.id))
            self.table.setItem(row, 1, QTableWidgetItem(acc.status))
            self.table.setItem(row, 2, QTableWidgetItem(str(acc.points)))
            self.table.setItem(row, 3, QTableWidgetItem(acc.last_run))
            self.table.setItem(row, 4, QTableWidgetItem(acc.message))
        
        if not self.accounts:
            QMessageBox.information(self, "提示", "未偵測到任何帳號，請在 accounts/ 資料夾內建立設定檔 (.txt 或 .json)")

    def start_all_tasks(self):
        if not self.accounts:
            QMessageBox.warning(self, "警告", "無可用帳號")
            return
            
        if self.worker and self.worker.isRunning():
            QMessageBox.warning(self, "警告", "任務正在執行中，請稍候")
            return

        # 鎖定按鈕
        self.btn_start_all.setEnabled(False)
        self.btn_load.setEnabled(False)
        
        headless = self.chk_headless.isChecked()
        self.worker = WorkerThread(self.accounts, headless=headless)
        self.worker.progress_signal.connect(self.on_task_progress)
        self.worker.finished_signal.connect(self.on_all_tasks_finished)
        self.worker.start()

    @Slot(str, str, str, str)
    def on_task_progress(self, acc_id, status, points, message):
        # 更新 Model
        for acc in self.accounts:
            if acc.id == acc_id:
                acc.status = status
                acc.points = points
                acc.message = message
                acc.last_run = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                break
        
        # 更新 Table
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item and item.text() == acc_id:
                self.table.setItem(row, 1, QTableWidgetItem(status))
                self.table.setItem(row, 2, QTableWidgetItem(str(points)))
                # 更新最後執行時間
                now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                self.table.setItem(row, 3, QTableWidgetItem(now_str))
                self.table.setItem(row, 4, QTableWidgetItem(message))
                break

    @Slot()
    def on_all_tasks_finished(self):
        self.btn_start_all.setEnabled(True)
        self.btn_load.setEnabled(True)
        logger.info("所有任務執行完畢 (流程結束)")
        # QMessageBox.information(self, "完成", "所有任務執行完畢") # 移除阻擋視窗

    def check_schedule(self):
        """
        每秒檢查一次是否到達設定時間
        """
        if not self.chk_schedule.isChecked():
            return

        now = QTime.currentTime()
        target = self.time_edit.time()
        
        # 檢查 時:分 是否一致
        if now.hour() == target.hour() and now.minute() == target.minute():
            current_date = QDate.currentDate()
            
            # 確保今天還沒跑過 (避免同一分鐘內重複觸發)
            if self.last_scheduled_run_date != current_date:
                self.last_scheduled_run_date = current_date
                
                logger.info(f"⏰ 定時任務觸發！時間：{target.toString('HH:mm')}")
                
                # 如果目前沒有任務在跑，就執行
                if not (self.worker and self.worker.isRunning()):
                    self.start_all_tasks()
                else:
                    logger.warning("定時任務觸發，但目前已有任務執行中，跳過本次排程。")

