@echo off
setlocal

REM Create venv if not exists
if not exist .venv (
	python -m venv .venv
)

call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install pyinstaller

REM Build using spec to ensure QtWebEngine resources collected
pyinstaller --noconfirm BrowserEmbedTool.spec

echo.
echo Build finished. Find the exe under dist\BrowserEmbedTool\BrowserEmbedTool.exe
endlocal
