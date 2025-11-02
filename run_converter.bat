@echo off
chcp 65001 >nul
title Konwerter Bazy Biblijnej

echo ==============================================
echo    AUTOMATYCZNY KONWERTER BAZY BIBLIJNEJ     
echo ==============================================
echo.

REM Sprawdź czy Python jest zainstalowany
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python nie jest zainstalowany!
    echo Zainstaluj Python 3.8+ ze strony python.org
    echo Upewnij się, że zaznaczyles "Add Python to PATH"
    pause
    exit /b 1
)

echo [OK] Python znaleziony
echo.

echo [INFO] Tworzenie środowiska wirtualnego...
python -m venv biblical_env

echo [INFO] Aktywacja środowiska...
call biblical_env\Scripts\activate.bat

echo [INFO] Aktualizacja pip...
python -m pip install --upgrade pip --quiet

echo [INFO] Instalacja wymaganych bibliotek...
pip install -r requirements.txt --quiet

echo.
echo ==============================================
echo        ROZPOCZYNAM POBIERANIE BAZY          
echo ==============================================
echo.

REM Uruchom główny skrypt
python process_biblical_knowledge.py

if %errorlevel% equ 0 (
    echo.
    echo [SUKCES] Wszystkie pliki zostały przetworzone!
    echo.
    echo Struktura plików:
    echo   - biblical_knowledge_txt\ - pełne dokumenty
    echo   - biblical_fragments\     - pofragmentowane pliki
    echo.
    echo Co dalej?
    echo 1. Otwórz katalog 'biblical_fragments'
    echo 2. Wybierz pliki do wgrania [max 10 naraz]
    echo 3. Wgraj do Projektu Claude przez interfejs webowy
    echo.
    
    echo Czy chcesz uruchomić inteligentny podział? [T/N]
    set /p smart=
    if /i "%smart%"=="T" (
        echo.
        echo Uruchamiam inteligentny podział...
        python smart_splitter.py
    )
) else (
    echo.
    echo [BŁĄD] Proces zakończył się z błędami.
    echo Sprawdź komunikaty powyżej i spróbuj ponownie.
)

echo.
echo ==============================================
pause
