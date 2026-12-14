@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul
cd /d "%~dp0.."
set "JAVA_DIR=org.banque.credit.java"
set "BIN=%JAVA_DIR%\bin"

where python >nul 2>nul
if %errorlevel%==0 (
    python scripts\verif_chaine.py
    if errorlevel 1 goto :erreur
) else (
    echo [avertissement] Python introuvable : verification XML/OCL ignoree.
)

where javac >nul 2>nul
if errorlevel 1 (
    echo [erreur] javac introuvable : installer un JDK 11 ou plus et l'ajouter au PATH.
    goto :erreur
)

if exist "%BIN%" rmdir /s /q "%BIN%"
mkdir "%BIN%"
set "SOURCES="
for /r "%JAVA_DIR%\src-gen" %%f in (*.java) do set SOURCES=!SOURCES! "%%f"
for /r "%JAVA_DIR%\src" %%f in (*.java) do set SOURCES=!SOURCES! "%%f"

javac -Xlint:all -Werror -encoding UTF-8 -d "%BIN%" !SOURCES!
if errorlevel 1 goto :erreur
echo Compilation reussie (aucun avertissement).
java -Dfile.encoding=UTF-8 -Dstdout.encoding=UTF-8 -cp "%BIN%" banque.credit.manuel.SimulateurManuel
if errorlevel 1 goto :erreur
endlocal
exit /b 0

:erreur
echo.
echo ECHEC : voir les messages ci-dessus.
endlocal
exit /b 1
