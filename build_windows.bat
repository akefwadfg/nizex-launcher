@echo off
REM Локальная сборка на Windows (нужны Python 3.10+ и, по желанию, Inno Setup 6)
python -m pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm --clean --windowed --name NizexLauncher --icon nizex.ico ^
  --add-data "nizex.ico;." --collect-submodules minecraft_launcher_lib nizex_launcher.py
if exist client xcopy /E /I /Y client dist\NizexLauncher\client >nul
echo.
echo Готово: dist\NizexLauncher\NizexLauncher.exe
where iscc >nul 2>nul && iscc installer.iss && echo Установщик: Output\NizexLauncherSetup.exe
pause
