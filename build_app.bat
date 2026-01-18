@echo off
echo Starting Build Process...
uv run pyinstaller --noconfirm --onedir --windowed --name "OiiOiiAutoSign" --add-data "accounts;accounts" --add-data "logs;logs" main.py
echo Build Complete. Check the 'dist' folder.
pause
