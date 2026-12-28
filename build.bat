@echo off
cd /d "%~dp0"
python -m pip install -r requirements.txt -r requirements-build.txt || exit /b 1
python prepare_model.py || exit /b 1
python selftest.py || exit /b 1
python -m PyInstaller --noconfirm --clean --windowed --name Afyaqaan --icon icon.ico --add-data "icon.ico;." --collect-all ctranslate2 --collect-all sentencepiece --collect-all customtkinter --collect-all docx --collect-all reportlab --collect-all arabic_reshaper --collect-all bidi --add-data "model;model" --add-data "glossary.csv;." app.py || exit /b 1
start /wait "" dist\Afyaqaan\Afyaqaan.exe --hubi || (type hubin-khalad.txt & exit /b 1)
where iscc >nul 2>nul && (set "ISCC=iscc") || (set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe")
"%ISCC%" installer.iss || exit /b 1
echo Diyaar: Output\Afyaqaan-Setup.exe
