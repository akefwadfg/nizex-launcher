# Nizex Launcher — установщик

Всё собирается автоматически на GitHub: ставить Python/Gradle не нужно.

1. Создай репозиторий на GitHub и загрузи в него ВСЁ содержимое этой папки (включая скрытую папку .github).
2. Открой вкладку Actions → Release Nizex Launcher → дождись зелёной галочки (5–10 минут).
3. В Releases скачай **NizexLauncherSetup.exe** — это обычный установщик:
   ярлыки на рабочем столе и в «Пуске», удаление через «Программы и компоненты».
4. Nizex Client (меню на правый Shift, Fullbright, FPS, прицел) уже внутри установщика
   и подключается к игре сам — в mods ничего класть не нужно.

Локальная сборка на Windows: `build_windows.bat` (нужен Python; для setup.exe ещё Inno Setup 6).
Версия: APP_VERSION в nizex_launcher.py и MyAppVersion в installer.iss.
