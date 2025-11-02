# 🚀 JAK WDROŻYĆ BAZĘ BIBLIJNĄ NA ZEWNĘTRZNY SERWER
## Instrukcja krok po kroku dla początkującego

### ✅ CO ZYSKUJESZ:
- **Całą bazę 31 dokumentów** dostępną 24/7
- **Profesjonalne wyszukiwanie** po datach, wersetach, tematach
- **Brak limitów** - Claude odpytuje serwer ile chce
- **Darmowy hosting** (Render.com)

---

## 📋 KROKI NA MACU:

### KROK 1: Dokończ konwersję plików
```bash
# Jeśli jeszcze nie zrobiłeś
cd ~/Downloads/biblical_converter_v2
./run_converter.sh
```

### KROK 2: Pobierz pliki serwera
Zapisz te 2 pliki w tym samym folderze:
- `biblical_server_pro.py` 
- `deploy_to_server.py`

### KROK 3: Przygotuj bazę danych
```bash
# Zainstaluj Flask
pip3 install flask flask-cors

# Uruchom indeksowanie
python3 deploy_to_server.py
```

To utworzy plik `biblical_index.db` z całą zaindeksowaną bazą.

### KROK 4: Załóż konto na GitHub
1. Wejdź na https://github.com
2. Kliknij "Sign up" (darmowe)
3. Potwierdź email

### KROK 5: Utwórz nowe repozytorium
1. Kliknij zielony przycisk "New" lub "+"
2. Nazwa: `biblical-api`
3. Ustaw jako "Private" (prywatne)
4. Kliknij "Create repository"

### KROK 6: Wgraj pliki na GitHub
```bash
# W folderze z plikami
git init
git add biblical_server_pro.py
git add biblical_index.db
git add requirements_server.txt
git add Procfile
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/TWOJA-NAZWA/biblical-api.git
git push -u origin main
```

### KROK 7: Wdróż na Render.com
1. Załóż konto na https://render.com (DARMOWE)
2. Kliknij "New +" → "Web Service"
3. Połącz z GitHub (autoryzuj dostęp)
4. Wybierz repo `biblical-api`
5. Wypełnij:
   - Name: `biblical-api`
   - Region: Frankfurt (EU)
   - Branch: main
   - Runtime: Python 3
   - Build: `pip install -r requirements_server.txt`
   - Start: `gunicorn biblical_server_pro:app`
6. Kliknij "Create Web Service"

### KROK 8: Czekaj 5 minut
Render zbuduje i uruchomi Twój serwer. 
Dostaniesz adres typu: `https://biblical-api.onrender.com`

---

## 🎯 JAK UŻYWAĆ W CLAUDE:

### Przykład 1: Szukanie słowa
**Ty:** "Sprawdź na https://biblical-api.onrender.com/api/search?q=miłosierdzie co mówią teksty o miłosierdziu"

**Claude:** *odpyta serwer i dostanie wszystkie fragmenty*

### Przykład 2: Teksty na dzień
**Ty:** "Pobierz z https://biblical-api.onrender.com/api/date/3 grudnia czytania na 3 grudnia"

### Przykład 3: Komentarz do wersetu
**Ty:** "Znajdź na https://biblical-api.onrender.com/api/verse/Mt/5/1 komentarz do Mt 5,1"

### Przykład 4: Temat
**Ty:** "Sprawdź https://biblical-api.onrender.com/api/topic/nawrócenie co o nawróceniu"

---

## ⚠️ ROZWIĄZYWANIE PROBLEMÓW:

### "Command not found: git"
```bash
# Zainstaluj git
brew install git
```

### "Permission denied"
```bash
# Użyj swojej nazwy użytkownika GitHub
git remote set-url origin https://TWOJA-NAZWA@github.com/TWOJA-NAZWA/biblical-api.git
```

### Render pokazuje błąd
- Sprawdź czy wgrałeś `biblical_index.db`
- Sprawdź czy w `requirements_server.txt` jest `flask`
- Zobacz logi w zakładce "Logs" na Render

### Serwer śpi (pierwsze zapytanie wolne)
To normalne na darmowym planie. Pierwsze zapytanie "budzi" serwer (30 sekund), potem działa szybko.

---

## 💡 WSKAZÓWKI:

1. **Zapisz adres serwera** - będziesz go często używać
2. **Render daje 750h darmowo** miesięcznie (wystarcza na 24/7)
3. **Możesz edytować** serwer przez GitHub - Render automatycznie zaktualizuje
4. **Backup:** zawsze trzymaj kopię `biblical_index.db`

---

## ✨ GOTOWE!
Masz teraz własne API z całą bazą biblijną, które Claude może odpytywać bez limitów!

**Potrzebujesz pomocy?** Pokaż mi dokładny komunikat błędu.
