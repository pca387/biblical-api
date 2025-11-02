# 📚 Automatyczny Konwerter Bazy Wiedzy Biblijnej

## 🎯 Cel projektu
Automatyczne pobieranie, konwersja i przygotowanie komentarzy biblijnych z serwera Netlify do formatu odpowiedniego dla Projektu Claude.

## ✨ Funkcje
- ✅ Automatyczne pobieranie wszystkich plików HTML
- ✅ Konwersja HTML → czysty tekst
- ✅ Inteligentny podział na fragmenty (max 12k słów)
- ✅ Zachowanie kontekstu biblijnego
- ✅ Gotowe do wgrania do Claude Projects

## 📋 Wymagania
- Python 3.8 lub nowszy
- Połączenie internetowe
- ~500 MB wolnego miejsca na dysku

## 🚀 Szybki start

### Windows:
```batch
1. Pobierz wszystkie pliki do jednego folderu
2. Kliknij dwukrotnie: run_converter.bat
3. Poczekaj na zakończenie procesu
4. Pliki znajdziesz w folderze 'biblical_fragments'
```

### Linux/Mac:
```bash
1. Pobierz wszystkie pliki do jednego folderu
2. Otwórz terminal w tym folderze
3. Uruchom: chmod +x run_converter.sh
4. Uruchom: ./run_converter.sh
5. Pliki znajdziesz w folderze 'biblical_fragments'
```

### Ręczna instalacja:
```bash
# Zainstaluj wymagania
pip install -r requirements.txt

# Uruchom główny skrypt
python process_biblical_knowledge.py

# Opcjonalnie: inteligentny podział
python smart_splitter.py
```

## 📂 Struktura plików wyjściowych

```
📁 biblical_knowledge_txt/      # Pełne dokumenty (oryginalne)
   ├── rok_a_karmie_was.txt
   ├── rok_b_karmie_was.txt
   └── ...

📁 biblical_fragments/          # Standardowy podział
   ├── rok_a_part_001.txt
   ├── rok_a_part_002.txt
   └── ...

📁 biblical_smart_fragments/    # Inteligentny podział (opcjonalny)
   ├── rok_a_smart_001.txt
   ├── rok_a_smart_002.txt
   └── ...
```

## 🔧 Konfiguracja

Możesz dostosować parametry w pliku `process_biblical_knowledge.py`:

```python
self.max_words_per_fragment = 12000  # Zmień rozmiar fragmentów
self.base_url = "..."                # Zmień źródło danych
```

## 📤 Wgrywanie do Claude Projects

### Krok po kroku:
1. **Otwórz Claude.ai** w przeglądarce
2. **Stwórz nowy projekt** lub otwórz istniejący
3. **Kliknij "Knowledge"** (Wiedza) w menu projektu
4. **Kliknij "Add content"** (Dodaj treść)
5. **Wybierz pliki** z folderu `biblical_fragments`:
   - Zalecane: 5-10 plików na raz
   - Poczekaj na przetworzenie każdej partii
6. **Testuj** zadając pytania o wgrane treści

### ⚠️ Limity Claude:
- Max rozmiar pojedynczego pliku: ~32k tokenów
- Max liczba plików w projekcie: zależy od planu
- Sugerowane: zacznij od najważniejszych dokumentów

## 🧠 Inteligentny podział (opcjonalny)

Skrypt `smart_splitter.py` oferuje bardziej zaawansowany podział:
- Rozpoznaje dni liturgiczne
- Zachowuje całe homilie/komentarze
- Dzieli według kontekstu biblijnego
- Dodaje metadane kontekstowe

Uruchomienie:
```bash
python smart_splitter.py
```

## 📊 Statystyki

Po zakończeniu procesu znajdziesz:
- `processing_stats.json` - statystyki pobierania
- `index_backup.json` - kopia indeksu źródłowego
- `smart_split_stats.json` - statystyki inteligentnego podziału

## 🐛 Rozwiązywanie problemów

### "Python nie jest zainstalowany"
→ Pobierz Python z https://python.org (zaznacz "Add to PATH")

### "Connection error"
→ Sprawdź połączenie internetowe
→ Spróbuj ponownie za kilka minut

### "Permission denied"
→ Linux/Mac: użyj `chmod +x run_converter.sh`
→ Windows: uruchom jako administrator

### Brak bibliotek
→ Uruchom: `pip install -r requirements.txt`

## 📝 Zawartość bazy wiedzy

Baza zawiera **31 dokumentów** (łącznie ponad 2.5 miliona słów):

### Główne kategorie:
- **Komentarze liturgiczne** (Rok A, B, C - Ojcowie Kościoła) - 3 tomy
- **Kazania radiowe** (o. Jacek Salij OP) - ponad 140 tys. słów
- **Komentarze do Ewangelii**:
  - św. Mateusz (2 części)
  - św. Marek 
  - św. Jan
  - św. Łukasz (2 części)
- **Listy apostolskie**:
  - List do Galatów
  - List do Rzymian
  - Listy św. Jana i św. Jakuba
  - List do Hebrajczyków
  - Listy do Koryntian
- **Apokalipsa św. Jana**
- **Dzieje Apostolskie**
- **Homilie i komentarze** (A. Draguła)
- **Inne teksty teologiczne**

### Formaty źródłowe:
- PDF - dokumenty cyfrowe i skanowane
- EPUB - e-booki teologiczne
- DOCX - dokumenty tekstowe

## 🤝 Wsparcie

W razie problemów:
1. Sprawdź sekcję "Rozwiązywanie problemów"
2. Przejrzyj logi w konsoli
3. Upewnij się, że masz wszystkie pliki

## 📜 Licencja

Skrypty konwersji są udostępnione do swobodnego użytku.
Treść komentarzy biblijnych podlega prawom autorskim ich twórców.

## ✅ Checklist przed uruchomieniem

- [ ] Python 3.8+ zainstalowany
- [ ] Wszystkie pliki w jednym folderze
- [ ] Połączenie internetowe aktywne
- [ ] ~500 MB wolnego miejsca
- [ ] Projekt Claude przygotowany

---

**Powodzenia z wgrywaniem wiedzy biblijnej do Claude! 🙏**
