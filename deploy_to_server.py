#!/usr/bin/env python3
"""
Skrypt przygotowujący dane i wdrażający na zewnętrzny serwer
"""

import os
import json
import requests
from biblical_server_pro import BiblicalIndexer

def prepare_and_index_all():
    """Przygotowuje i indeksuje wszystkie dokumenty"""
    
    print("""
    ╔══════════════════════════════════════════════╗
    ║   PRZYGOTOWANIE DO WDROŻENIA NA SERWER       ║
    ╚══════════════════════════════════════════════╝
    """)
    
    # Sprawdź czy mamy pliki
    if not os.path.exists("biblical_knowledge_txt"):
        print("❌ Brak plików! Najpierw uruchom konwersję:")
        print("   python process_biblical_knowledge.py")
        return False
    
    print("📚 Indeksuję dokumenty...")
    
    # Inicjalizuj indekser
    indexer = BiblicalIndexer()
    
    # Wczytaj wszystkie dokumenty
    docs_dir = "biblical_knowledge_txt"
    documents = []
    
    for filename in os.listdir(docs_dir):
        if filename.endswith('.txt'):
            filepath = os.path.join(docs_dir, filename)
            doc_id = filename.replace('.txt', '')
            
            print(f"  📖 Wczytuję: {doc_id}")
            
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Wyciągnij tytuł z metadanych
            title = doc_id  # Domyślny tytuł
            lines = content.split('\n')
            for line in lines[:10]:
                if 'Tytuł:' in line:
                    title = line.split('Tytuł:')[1].strip()
                    break
            
            # Indeksuj dokument
            indexer.index_document(doc_id, title, content, filename)
    
    print(f"\n✅ Zaindeksowano {len(os.listdir(docs_dir))} dokumentów")
    print(f"📊 Baza danych: biblical_index.db")
    
    # Generuj plik konfiguracyjny dla serwera
    config = {
        "database": "biblical_index.db",
        "documents_count": len(os.listdir(docs_dir)),
        "api_version": "1.0",
        "endpoints": [
            "/api/search",
            "/api/date/{date}",
            "/api/verse/{book}/{chapter}/{verse}",
            "/api/topic/{topic}",
            "/api/document/{doc_id}",
            "/api/stats"
        ]
    }
    
    with open('server_config.json', 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    
    print("\n📝 Utworzono plik konfiguracyjny: server_config.json")
    
    return True

def create_deployment_files():
    """Tworzy pliki potrzebne do wdrożenia"""
    
    # requirements.txt dla serwera
    with open('requirements_server.txt', 'w') as f:
        f.write("""flask>=2.3.0
flask-cors>=4.0.0
gunicorn>=21.2.0
sqlite3
""")
    
    # Procfile dla Heroku/Render
    with open('Procfile', 'w') as f:
        f.write("web: gunicorn biblical_server_pro:app\n")
    
    # render.yaml dla Render.com
    with open('render.yaml', 'w') as f:
        f.write("""services:
  - type: web
    name: biblical-api
    env: python
    buildCommand: pip install -r requirements_server.txt
    startCommand: gunicorn biblical_server_pro:app
    envVars:
      - key: ADMIN_PASSWORD
        generateValue: true
""")
    
    # railway.json dla Railway
    with open('railway.json', 'w') as f:
        f.write("""{
  "$schema": "https://railway.app/railway.schema.json",
  "build": {
    "builder": "NIXPACKS"
  },
  "deploy": {
    "startCommand": "gunicorn biblical_server_pro:app"
  }
}
""")
    
    # .gitignore
    with open('.gitignore', 'w') as f:
        f.write("""*.pyc
__pycache__/
.env
biblical_knowledge_txt/
biblical_fragments/
*.db
*.db-journal
""")
    
    print("\n📦 Utworzono pliki wdrożeniowe:")
    print("  • requirements_server.txt")
    print("  • Procfile (Heroku/Render)")
    print("  • render.yaml (Render.com)")
    print("  • railway.json (Railway)")
    print("  • .gitignore")

def generate_deployment_guide():
    """Generuje szczegółową instrukcję wdrożenia"""
    
    guide = """
# 🚀 INSTRUKCJA WDROŻENIA NA ZEWNĘTRZNY SERWER

## OPCJA 1: Render.com (DARMOWY)

1. **Załóż konto** na https://render.com
2. **Utwórz nowe repo** na GitHub i wgraj pliki:
   - biblical_server_pro.py
   - biblical_index.db
   - requirements_server.txt
   - render.yaml
   
3. **W Render.com:**
   - Kliknij "New +"
   - Wybierz "Web Service"
   - Połącz z GitHub
   - Wybierz swoje repo
   - Kliknij "Create Web Service"
   
4. **Twój serwer będzie dostępny pod:**
   https://nazwa-serwisu.onrender.com

## OPCJA 2: Railway.app

1. **Załóż konto** na https://railway.app
2. **Kliknij "New Project"**
3. **Deploy from GitHub repo**
4. **Wybierz repo** z plikami
5. **Railway automatycznie** wykryje i uruchomi

## OPCJA 3: PythonAnywhere (DARMOWY)

1. **Załóż darmowe konto** na https://www.pythonanywhere.com
2. **Wgraj pliki** przez zakładkę "Files"
3. **Otwórz konsolę Bash** i uruchom:
   ```bash
   pip3.10 install --user flask flask-cors
   ```
4. **Utwórz aplikację Web:**
   - Go to "Web" tab
   - Add a new web app
   - Choose Flask
   - Python 3.10
   
5. **W pliku wsgi.py** wpisz:
   ```python
   import sys
   sys.path.append('/home/username')
   from biblical_server_pro import app as application
   ```
   
6. **Twój serwer:** https://username.pythonanywhere.com

## OPCJA 4: VPS (DigitalOcean/Linode)

```bash
# Na serwerze Ubuntu
sudo apt update
sudo apt install python3-pip nginx
pip3 install flask flask-cors gunicorn

# Uruchom
gunicorn -w 4 -b 0.0.0.0:5000 biblical_server_pro:app
```

## 📝 JAK UŻYWAĆ W CLAUDE

Po wdrożeniu, w Claude możesz pisać:

> "Sprawdź na https://twoj-serwer.onrender.com/api/search?q=miłosierdzie 
> co teksty mówią o miłosierdziu"

> "Znajdź na https://twoj-serwer.onrender.com/api/date/3 grudnia 
> teksty na 3 grudnia"

> "Pobierz komentarz do Mt 5,1 z 
> https://twoj-serwer.onrender.com/api/verse/Mt/5/1"

## ⚡ TESTOWANIE LOKALNE

Przed wdrożeniem przetestuj lokalnie:
```bash
python biblical_server_pro.py
```

Otwórz: http://localhost:5000

## 🔐 BEZPIECZEŃSTWO

Ustaw zmienną środowiskową ADMIN_PASSWORD dla endpointu /api/index

## 📊 MONITOROWANIE

- Render.com - automatyczne metryki
- Railway - wbudowany monitoring  
- PythonAnywhere - logi w zakładce "Log files"

---
GOTOWE! Twoja baza biblijna będzie dostępna 24/7 dla Claude 🎉
"""
    
    with open('DEPLOYMENT_GUIDE.md', 'w', encoding='utf-8') as f:
        f.write(guide)
    
    print("\n📖 Utworzono instrukcję: DEPLOYMENT_GUIDE.md")

def main():
    """Główna funkcja"""
    
    # Przygotuj i zaindeksuj
    if prepare_and_index_all():
        # Utwórz pliki wdrożeniowe
        create_deployment_files()
        
        # Generuj instrukcję
        generate_deployment_guide()
        
        print("\n" + "="*50)
        print("✅ WSZYSTKO GOTOWE DO WDROŻENIA!")
        print("="*50)
        print("\n📋 NASTĘPNE KROKI:")
        print("1. Przeczytaj DEPLOYMENT_GUIDE.md")
        print("2. Wybierz platformę (Render/Railway/PythonAnywhere)")
        print("3. Wgraj pliki na GitHub")
        print("4. Wdróż według instrukcji")
        print("\n🎯 Za 10 minut będziesz mieć działający serwer!")
        
if __name__ == "__main__":
    main()
