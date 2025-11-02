#!/usr/bin/env python3
"""
Skrypt przygotowujący dane i wdrażający na zewnętrzny serwer
WERSJA POPRAWIONA - bez błędów parsowania
"""

import os
import json
import sqlite3
from contextlib import contextmanager

class SimpleBiblicalIndexer:
    def __init__(self, db_path="biblical_index.db"):
        self.db_path = db_path
        self.init_database()
        
    @contextmanager
    def get_db(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def init_database(self):
        """Tworzy prostą strukturę bazy danych"""
        with self.get_db() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    word_count INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                
                CREATE TABLE IF NOT EXISTS fragments (
                    id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL,
                    section_number INTEGER,
                    content TEXT NOT NULL,
                    word_count INTEGER,
                    search_text TEXT,
                    FOREIGN KEY (document_id) REFERENCES documents(id)
                );
                
                -- Indeks dla szybkiego wyszukiwania
                CREATE INDEX IF NOT EXISTS idx_search_text ON fragments(search_text);
            """)
            conn.commit()
    
    def normalize_text(self, text):
        """Normalizuje tekst do wyszukiwania"""
        replacements = {
            'ą': 'a', 'ć': 'c', 'ę': 'e', 'ł': 'l', 
            'ń': 'n', 'ó': 'o', 'ś': 's', 'ź': 'z', 'ż': 'z',
            'Ą': 'A', 'Ć': 'C', 'Ę': 'E', 'Ł': 'L',
            'Ń': 'N', 'Ó': 'O', 'Ś': 'S', 'Ź': 'Z', 'Ż': 'Z'
        }
        for pl, en in replacements.items():
            text = text.replace(pl, en)
        return text.lower()
    
    def split_into_sections(self, text, max_words=1000):
        """Dzieli tekst na sekcje"""
        lines = text.split('\n')
        sections = []
        current_section = []
        current_words = 0
        
        for line in lines:
            line_words = len(line.split())
            
            if current_words + line_words > max_words and current_section:
                sections.append('\n'.join(current_section))
                current_section = [line]
                current_words = line_words
            else:
                current_section.append(line)
                current_words += line_words
        
        if current_section:
            sections.append('\n'.join(current_section))
        
        return sections if sections else [text]
    
    def index_document(self, doc_id, title, content):
        """Indeksuje dokument - UPROSZCZONA WERSJA"""
        print(f"  📖 Indeksuję: {title}")
        
        with self.get_db() as conn:
            # Dodaj dokument
            conn.execute("""
                INSERT OR REPLACE INTO documents (id, title, word_count)
                VALUES (?, ?, ?)
            """, (doc_id, title, len(content.split())))
            
            # Podziel na fragmenty
            fragments = self.split_into_sections(content)
            
            for i, fragment_text in enumerate(fragments, 1):
                fragment_id = f"{doc_id}_f{i:03d}"
                search_text = self.normalize_text(fragment_text)
                
                conn.execute("""
                    INSERT OR REPLACE INTO fragments 
                    (id, document_id, section_number, content, word_count, search_text)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (fragment_id, doc_id, i, fragment_text, 
                      len(fragment_text.split()), search_text))
            
            conn.commit()
            print(f"    ✓ Utworzono {len(fragments)} fragmentów")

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
    
    print("📚 Indeksuję dokumenty...\n")
    
    # Inicjalizuj indekser
    indexer = SimpleBiblicalIndexer()
    
    # Wczytaj wszystkie dokumenty
    docs_dir = "biblical_knowledge_txt"
    count = 0
    
    for filename in sorted(os.listdir(docs_dir)):
        if filename.endswith('.txt'):
            filepath = os.path.join(docs_dir, filename)
            doc_id = filename.replace('.txt', '')
            
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Wyciągnij tytuł z metadanych
            title = doc_id.replace('_', ' ').title()
            lines = content.split('\n')
            for line in lines[:10]:
                if 'Tytuł:' in line:
                    title = line.split('Tytuł:')[1].strip()
                    break
            
            # Indeksuj dokument
            indexer.index_document(doc_id, title, content)
            count += 1
    
    print(f"\n✅ Zaindeksowano {count} dokumentów")
    print(f"📊 Baza danych utworzona: biblical_index.db")
    
    # Sprawdź rozmiar bazy
    if os.path.exists('biblical_index.db'):
        size = os.path.getsize('biblical_index.db') / 1024 / 1024
        print(f"💾 Rozmiar bazy: {size:.2f} MB")
    
    return True

def create_deployment_files():
    """Tworzy pliki potrzebne do wdrożenia"""
    
    print("\n📦 Tworzę pliki wdrożeniowe...")
    
    # requirements.txt dla serwera
    with open('requirements.txt', 'w') as f:
        f.write("""flask>=2.3.0
flask-cors>=4.0.0
gunicorn>=21.2.0
""")
    print("  ✓ requirements.txt")
    
    # Procfile dla Heroku/Render
    with open('Procfile', 'w') as f:
        f.write("web: gunicorn biblical_server_simple:app\n")
    print("  ✓ Procfile")
    
    # .gitignore
    with open('.gitignore', 'w') as f:
        f.write("""*.pyc
__pycache__/
venv/
.env
biblical_knowledge_txt/
biblical_fragments/
*.db-journal
""")
    print("  ✓ .gitignore")

def main():
    """Główna funkcja"""
    
    # Przygotuj i zaindeksuj
    if prepare_and_index_all():
        # Utwórz pliki wdrożeniowe
        create_deployment_files()
        
        print("\n" + "="*50)
        print("✅ WSZYSTKO GOTOWE DO WDROŻENIA!")
        print("="*50)
        print("\n📋 NASTĘPNE KROKI:")
        print("1. Przetestuj lokalnie: python biblical_server_simple.py")
        print("2. Wgraj na GitHub")
        print("3. Wdróż na Render.com")
        print("\n🎯 Za 10 minut będziesz mieć działający serwer!")
        
if __name__ == "__main__":
    main()
