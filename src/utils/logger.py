import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from PySide6.QtCore import QObject, Signal

class Signaller(QObject):
    log_signal = Signal(str)

signaller = Signaller()

class QtSignallerHandler(logging.Handler):
    def emit(self, record):
        try:
            msg = self.format(record)
            signaller.log_signal.emit(msg)
        except Exception:
            self.handleError(record)

def setup_logger(name="OiiOiiApp"):
    logger = logging.getLogger(name)
    logger.setLevel(logging.INFO)
    logger.handlers = []  # 清除既有 handlers

    # 輸出格式
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s', datefmt='%Y-%m-%d %H:%M:%S')

    # 1. Console Handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # 2. File Handler (Rotating)
    log_dir = "logs"
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    file_handler = RotatingFileHandler(
        os.path.join(log_dir, "app.log"),
        maxBytes=1024 * 1024 * 5,  # 5MB
        backupCount=5,
        encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    # 3. Qt Signal Handler (for GUI)
    qt_handler = QtSignallerHandler()
    qt_handler.setFormatter(formatter)
    logger.addHandler(qt_handler)

    return logger

# 全域 Logger 實例
logger = setup_logger()
