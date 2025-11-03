# Biblical Knowledge Base API

API REST z bazą 31 tekstów biblijnych, gotowe do integracji z Claude AI.

## 📋 Zawartość projektu

- **biblical_server_simple.py** - serwer Flask z API
- **biblical_index.db** - baza SQLite z 31 dokumentami
- **requirements.txt** - zależności Python
- **render.yaml** - konfiguracja dla Render.com

## 🚀 Lokalne uruchomienie

```bash
# Aktywacja virtual environment
source venv/bin/activate

# Instalacja zależności
pip install -r requirements.txt

# Uruchomienie serwera
python biblical_server_simple.py
```

Serwer będzie dostępny na: http://localhost:5001

## 📡 API Endpoints

- `GET /` - Strona główna z dokumentacją
- `GET /api/search?q=słowo` - Wyszukiwanie w tekstach
- `GET /api/documents` - Lista wszystkich dokumentów
- `GET /api/document/{id}` - Pobierz konkretny dokument
- `GET /api/stats` - Statystyki bazy danych
- `GET /api/health` - Status serwera

## 🌐 Wdrożenie na Render.com

### Krok 1: Przygotowanie repozytorium Git

```bash
cd ~/Documents/KonwersjaDoProjektuClaude
git init
git add .
git commit -m "Initial commit - Biblical API"
```

### Krok 2: GitHub

1. Utwórz nowe repozytorium na GitHub
2. Połącz lokalne repo z GitHub:
```bash
git remote add origin https://github.com/TWOJE_KONTO/biblical-api.git
git branch -M main
git push -u origin main
```

### Krok 3: Render.com

1. Zaloguj się na [Render.com](https://render.com)
2. Kliknij "New +" → "Web Service"
3. Połącz z GitHub i wybierz swoje repozytorium
4. Render automatycznie wykryje plik `render.yaml`
5. Kliknij "Create Web Service"

### Krok 4: Po wdrożeniu

Twoje API będzie dostępne pod adresem:
```
https://biblical-api-xxxx.onrender.com
```

## 🔧 Konfiguracja dla Claude

Po wdrożeniu możesz podać Claude'owi adres swojego API:
```
Mam API z tekstami biblijnymi dostępne pod adresem:
https://biblical-api-xxxx.onrender.com

Możesz je odpytywać używając endpointów:
- /api/search?q=słowo - do wyszukiwania
- /api/documents - lista dokumentów
- /api/document/1 - konkretny dokument
```

## 📝 Uwagi

- Bezpłatny plan Render może mieć opóźnienia przy pierwszym wywołaniu (cold start)
- API obsługuje CORS, więc można je wywoływać z dowolnej domeny
- Baza danych jest tylko do odczytu

## 🐛 Rozwiązywanie problemów

Jeśli API nie działa:
1. Sprawdź logi w panelu Render
2. Upewnij się, że `biblical_index.db` jest w repozytorium
3. Sprawdź czy wszystkie pliki są poprawnie scommitowane

## 📧 Kontakt

W razie problemów, możesz zapytać Claude o pomoc!
