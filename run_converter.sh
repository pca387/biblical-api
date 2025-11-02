#!/bin/bash

# Automatyczny skrypt instalacji i uruchomienia konwertera
# Baza wiedzy biblijnej -> pliki TXT dla Claude

echo "=============================================="
echo "   AUTOMATYCZNY KONWERTER BAZY BIBLIJNEJ     "
echo "=============================================="
echo ""

# Sprawdź czy Python jest zainstalowany
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 nie jest zainstalowany!"
    echo "Zainstaluj Python 3.8+ i uruchom ponownie."
    exit 1
fi

echo "✓ Python znaleziony: $(python3 --version)"
echo ""

# Utwórz środowisko wirtualne
echo "📦 Tworzenie środowiska wirtualnego..."
python3 -m venv biblical_env

# Aktywuj środowisko wirtualne
echo "🔧 Aktywacja środowiska..."
source biblical_env/bin/activate 2>/dev/null || biblical_env\Scripts\activate

# Aktualizuj pip
echo "📚 Aktualizacja pip..."
pip install --upgrade pip --quiet

# Zainstaluj wymagane pakiety
echo "📥 Instalacja wymaganych bibliotek..."
pip install -r requirements.txt --quiet

echo ""
echo "✅ Środowisko gotowe!"
echo ""
echo "=============================================="
echo "        ROZPOCZYNAM POBIERANIE BAZY          "
echo "=============================================="
echo ""

# Uruchom główny skrypt
python3 process_biblical_knowledge.py

# Sprawdź czy proces zakończył się sukcesem
if [ $? -eq 0 ]; then
    echo ""
    echo "✨ SUKCES! Wszystkie pliki zostały przetworzone."
    echo ""
    echo "📂 Struktura plików:"
    echo "   biblical_knowledge_txt/ - pełne dokumenty"
    echo "   biblical_fragments/     - pofragmentowane pliki"
    echo ""
    echo "🎯 Co dalej?"
    echo "1. Otwórz katalog 'biblical_fragments'"
    echo "2. Wybierz pliki do wgrania (max 10 naraz)"
    echo "3. Wgraj do Projektu Claude przez interfejs webowy"
    echo ""
else
    echo ""
    echo "⚠️ Proces zakończył się z błędami."
    echo "Sprawdź logi powyżej i spróbuj ponownie."
fi

# Deaktywuj środowisko wirtualne
deactivate 2>/dev/null || true

echo "=============================================="
echo "Naciśnij ENTER aby zakończyć..."
read
