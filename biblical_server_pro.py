#!/usr/bin/env python3
"""
Profesjonalny serwer API z indeksowaniem tekstów biblijnych
Gotowy do wdrożenia na Render.com, Railway lub PythonAnywhere
"""

from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
import os
import json
import re
from datetime import datetime
from typing import List, Dict, Optional
import hashlib
from dataclasses import dataclass, asdict
import sqlite3
from contextlib import contextmanager

app = Flask(__name__)
CORS(app)  # Pozwala Claude odpytywać z przeglądarki

# ===== MODEL DANYCH =====

@dataclass
class BiblicalFragment:
    id: str
    document_id: str
    document_title: str
    content: str
    section_number: int
    word_count: int
    liturgical_date: Optional[str] = None
    biblical_refs: List[str] = None
    topics: List[str] = None
    search_text: str = ""  # Tekst do przeszukiwania (lowercase, bez polskich znaków)

# ===== INDEKSOWANIE =====

class BiblicalIndexer:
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
        """Tworzy strukturę bazy danych"""
        with self.get_db() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS documents (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    original_file TEXT,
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
                    liturgical_date TEXT,
                    FOREIGN KEY (document_id) REFERENCES documents(id)
                );
                
                CREATE TABLE IF NOT EXISTS biblical_refs (
                    fragment_id TEXT NOT NULL,
                    book TEXT NOT NULL,
                    chapter INTEGER,
                    verse_start INTEGER,
                    verse_end INTEGER,
                    ref_text TEXT,
                    FOREIGN KEY (fragment_id) REFERENCES fragments(id)
                );
                
                CREATE TABLE IF NOT EXISTS topics (
                    fragment_id TEXT NOT NULL,
                    topic TEXT NOT NULL,
                    weight REAL DEFAULT 1.0,
                    FOREIGN KEY (fragment_id) REFERENCES fragments(id)
                );
                
                -- Indeksy dla szybkiego wyszukiwania
                CREATE INDEX IF NOT EXISTS idx_search_text ON fragments(search_text);
                CREATE INDEX IF NOT EXISTS idx_liturgical_date ON fragments(liturgical_date);
                CREATE INDEX IF NOT EXISTS idx_biblical_book ON biblical_refs(book);
                CREATE INDEX IF NOT EXISTS idx_topics ON topics(topic);
                CREATE INDEX IF NOT EXISTS idx_refs_fragment ON biblical_refs(fragment_id);
                CREATE INDEX IF NOT EXISTS idx_topics_fragment ON topics(fragment_id);
            """)
            conn.commit()
    
    def normalize_text(self, text: str) -> str:
        """Normalizuje tekst do wyszukiwania (usuwa polskie znaki)"""
        replacements = {
            'ą': 'a', 'ć': 'c', 'ę': 'e', 'ł': 'l', 
            'ń': 'n', 'ó': 'o', 'ś': 's', 'ź': 'z', 'ż': 'z',
            'Ą': 'A', 'Ć': 'C', 'Ę': 'E', 'Ł': 'L',
            'Ń': 'N', 'Ó': 'O', 'Ś': 'S', 'Ź': 'Z', 'Ż': 'Z'
        }
        for pl, en in replacements.items():
            text = text.replace(pl, en)
        return text.lower()
    
    def extract_biblical_refs(self, text: str) -> List[Dict]:
        """Wyciąga odniesienia biblijne z tekstu"""
        refs = []
        
        # Wzorce dla różnych formatów cytatów
        patterns = [
            r'(\w+)\s+(\d+)[,:]\s*(\d+)(?:-(\d+))?',  # Np. Mt 5,1-10
            r'(\d\s+)?([A-Z][a-z]+)\s+(\d+)[,:]\s*(\d+)',  # Np. 1 Kor 13,4
        ]
        
        books_map = {
            'Mt': 'Mateusz', 'Mk': 'Marek', 'Łk': 'Łukasz', 'J': 'Jan',
            'Dz': 'Dzieje', 'Rz': 'Rzymian', 'Kor': 'Koryntian',
            'Ga': 'Galatów', 'Ef': 'Efezjan', 'Flp': 'Filipian',
            'Kol': 'Kolosan', 'Tes': 'Tesaloniczan', 'Tm': 'Tymoteusz',
            'Tt': 'Tytus', 'Flm': 'Filemon', 'Hbr': 'Hebrajczyków',
            'Jk': 'Jakub', 'P': 'Piotr', 'Jud': 'Juda', 'Ap': 'Apokalipsa',
            'Rdz': 'Rodzaju', 'Wj': 'Wyjścia', 'Kpł': 'Kapłańska',
            'Lb': 'Liczb', 'Pwt': 'Powtórzonego', 'Joz': 'Jozuego',
            'Ps': 'Psalm', 'Prz': 'Przysłów', 'Iz': 'Izajasz',
            'Jr': 'Jeremiasz', 'Ez': 'Ezechiel', 'Dn': 'Daniel'
        }
        
        for pattern in patterns:
            matches = re.finditer(pattern, text)
            for match in matches:
                groups = match.groups()
                book = groups[0] if not groups[0].isdigit() else f"{groups[0]}{groups[1]}"
                
                # Mapuj skrót na pełną nazwę
                book_full = books_map.get(book, book)
                
                refs.append({
                    'book': book_full,
                    'chapter': int(groups[-3]) if groups[-3] else None,
                    'verse_start': int(groups[-2]) if groups[-2] else None,
                    'verse_end': int(groups[-1]) if groups[-1] else None,
                    'ref_text': match.group(0)
                })
        
        return refs
    
    def extract_liturgical_date(self, text: str) -> Optional[str]:
        """Wyciąga datę liturgiczną z tekstu"""
        # Wzorce dat liturgicznych
        patterns = [
            r'(\d+)\s+(stycznia|lutego|marca|kwietnia|maja|czerwca|lipca|sierpnia|września|października|listopada|grudnia)',
            r'(Niedziela|Poniedziałek|Wtorek|Środa|Czwartek|Piątek|Sobota)\s+(\d+)\s+tygodnia',
            r'(Adwent|Wielki Post|Wielkanoc|Boże Narodzenie|Objawienie|Zesłanie)',
            r'(\d+)\s+(Niedziela)\s+(zwykła|Adwentu|Wielkiego Postu|Wielkanocna)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(0)
        
        return None
    
    def extract_topics(self, text: str) -> List[Dict]:
        """Wyciąga główne tematy z tekstu"""
        topics = []
        
        # Słowa kluczowe i ich wagi
        keywords = {
            'miłość': 2.0, 'miłosierdzie': 2.0, 'przebaczenie': 1.8,
            'nawrócenie': 1.8, 'wiara': 1.8, 'nadzieja': 1.8,
            'modlitwa': 1.5, 'eucharystia': 2.0, 'chrzest': 1.5,
            'zmartwychwstanie': 2.0, 'zbawienie': 2.0, 'grzech': 1.5,
            'pokuta': 1.5, 'łaska': 1.8, 'duch święty': 2.0,
            'krzyż': 1.8, 'cierpienie': 1.5, 'radość': 1.5,
            'pokój': 1.5, 'sprawiedliwość': 1.5, 'męka': 1.8,
            'paschał': 1.8, 'adwent': 1.5, 'wielki post': 1.5,
            'sakrament': 1.8, 'błogosławieństwo': 1.5, 'świętość': 1.8,
            'apostoł': 1.5, 'uczeń': 1.5, 'kościół': 1.8,
            'wspólnota': 1.5, 'służba': 1.5, 'powołanie': 1.8
        }
        
        text_lower = text.lower()
        for keyword, weight in keywords.items():
            count = text_lower.count(keyword)
            if count > 0:
                topics.append({
                    'topic': keyword,
                    'weight': weight * (1 + count * 0.1)  # Waga rośnie z liczbą wystąpień
                })
        
        # Sortuj według wagi
        topics.sort(key=lambda x: x['weight'], reverse=True)
        return topics[:10]  # Top 10 tematów
    
    def index_document(self, doc_id: str, title: str, content: str, original_file: str = None):
        """Indeksuje cały dokument"""
        print(f"📚 Indeksuję: {title}")
        
        with self.get_db() as conn:
            # Dodaj dokument
            conn.execute("""
                INSERT OR REPLACE INTO documents (id, title, original_file, word_count)
                VALUES (?, ?, ?, ?)
            """, (doc_id, title, original_file, len(content.split())))
            
            # Podziel na fragmenty
            fragments = self.split_into_sections(content)
            
            for i, fragment_text in enumerate(fragments, 1):
                fragment_id = f"{doc_id}_f{i:03d}"
                
                # Normalizuj tekst do wyszukiwania
                search_text = self.normalize_text(fragment_text)
                
                # Wyciągnij metadane
                liturgical_date = self.extract_liturgical_date(fragment_text)
                biblical_refs = self.extract_biblical_refs(fragment_text)
                topics = self.extract_topics(fragment_text)
                
                # Zapisz fragment
                conn.execute("""
                    INSERT OR REPLACE INTO fragments 
                    (id, document_id, section_number, content, word_count, search_text, liturgical_date)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (fragment_id, doc_id, i, fragment_text, len(fragment_text.split()),
                      search_text, liturgical_date))
                
                # Zapisz odniesienia biblijne
                for ref in biblical_refs:
                    conn.execute("""
                        INSERT INTO biblical_refs 
                        (fragment_id, book, chapter, verse_start, verse_end, ref_text)
                        VALUES (?, ?, ?, ?, ?, ?)
                    """, (fragment_id, ref['book'], ref.get('chapter'), 
                          ref.get('verse_start'), ref.get('verse_end'), ref['ref_text']))
                
                # Zapisz tematy
                for topic in topics:
                    conn.execute("""
                        INSERT INTO topics (fragment_id, topic, weight)
                        VALUES (?, ?, ?)
                    """, (fragment_id, topic['topic'], topic['weight']))
            
            conn.commit()
            print(f"  ✓ Zaindeksowano {len(fragments)} fragmentów")
    
    def split_into_sections(self, text: str, max_words: int = 1000) -> List[str]:
        """Dzieli tekst na logiczne sekcje"""
        # Markery sekcji
        section_markers = [
            r'^#{1,3}\s+',  # Nagłówki markdown
            r'^\d+\.\s+[A-Z]',  # Numeracja
            r'^(Niedziela|Poniedziałek|Wtorek|Środa|Czwartek|Piątek|Sobota)',
            r'^(CZYTANIE|EWANGELIA|PSALM|HOMILIA|KOMENTARZ)',
        ]
        
        lines = text.split('\n')
        sections = []
        current_section = []
        current_words = 0
        
        for line in lines:
            # Sprawdź czy to początek nowej sekcji
            is_new_section = any(re.match(marker, line.strip()) for marker in section_markers)
            
            if is_new_section and current_section:
                # Zapisz poprzednią sekcję
                sections.append('\n'.join(current_section))
                current_section = [line]
                current_words = len(line.split())
            elif current_words > max_words and current_section:
                # Sekcja za długa, podziel
                sections.append('\n'.join(current_section))
                current_section = [line]
                current_words = len(line.split())
            else:
                current_section.append(line)
                current_words += len(line.split())
        
        # Dodaj ostatnią sekcję
        if current_section:
            sections.append('\n'.join(current_section))
        
        return sections

# ===== API ENDPOINTS =====

indexer = BiblicalIndexer()

@app.route('/')
def home():
    """Strona główna z dokumentacją API"""
    return render_template_string("""
<!DOCTYPE html>
<html>
<head>
    <title>📚 API Tekstów Biblijnych</title>
    <style>
        body { font-family: Arial, sans-serif; max-width: 1200px; margin: 0 auto; padding: 20px; }
        h1 { color: #2c3e50; }
        .endpoint { background: #f4f4f4; padding: 10px; margin: 10px 0; border-radius: 5px; }
        code { background: #e8e8e8; padding: 2px 5px; border-radius: 3px; }
        .example { color: #27ae60; }
    </style>
</head>
<body>
    <h1>📚 API Tekstów Biblijnych</h1>
    <p>Pełna baza 31 dokumentów teologicznych z profesjonalnym indeksowaniem.</p>
    
    <h2>🔍 Endpoints</h2>
    
    <div class="endpoint">
        <h3>GET /api/search</h3>
        <p>Wyszukiwanie pełnotekstowe</p>
        <p>Parametry:</p>
        <ul>
            <li><code>q</code> - zapytanie (wymagane)</li>
            <li><code>limit</code> - max wyników (domyślnie 10)</li>
        </ul>
        <p class="example">Przykład: <a href="/api/search?q=miłosierdzie">/api/search?q=miłosierdzie</a></p>
    </div>
    
    <div class="endpoint">
        <h3>GET /api/date/{date}</h3>
        <p>Teksty na konkretny dzień liturgiczny</p>
        <p class="example">Przykład: <a href="/api/date/3 grudnia">/api/date/3 grudnia</a></p>
    </div>
    
    <div class="endpoint">
        <h3>GET /api/verse/{book}/{chapter}/{verse}</h3>
        <p>Komentarze do konkretnego wersetu</p>
        <p class="example">Przykład: <a href="/api/verse/Mt/5/1">/api/verse/Mt/5/1</a></p>
    </div>
    
    <div class="endpoint">
        <h3>GET /api/topic/{topic}</h3>
        <p>Teksty na dany temat</p>
        <p class="example">Przykład: <a href="/api/topic/miłość">/api/topic/miłość</a></p>
    </div>
    
    <div class="endpoint">
        <h3>GET /api/document/{doc_id}</h3>
        <p>Pobierz cały dokument</p>
        <p class="example">Przykład: <a href="/api/document/rok_a_karmie_was">/api/document/rok_a_karmie_was</a></p>
    </div>
    
    <div class="endpoint">
        <h3>GET /api/stats</h3>
        <p>Statystyki bazy danych</p>
        <p class="example"><a href="/api/stats">/api/stats</a></p>
    </div>
    
    <h2>📖 Jak używać w Claude?</h2>
    <p>Po wdrożeniu serwera, w Claude możesz pisać:</p>
    <blockquote>
        "Sprawdź w API na https://twoj-serwer.com/api/search?q=nawrócenie co mówią teksty o nawróceniu"
    </blockquote>
    
    <h2>🚀 Wdrożenie</h2>
    <p>Serwer gotowy do wdrożenia na:</p>
    <ul>
        <li>Render.com (darmowy plan)</li>
        <li>Railway.app</li>
        <li>PythonAnywhere</li>
        <li>Heroku</li>
        <li>Twój własny VPS</li>
    </ul>
</body>
</html>
    """)

@app.route('/api/search')
def search():
    """Wyszukiwanie pełnotekstowe"""
    query = request.args.get('q', '').strip()
    limit = int(request.args.get('limit', 10))
    
    if not query:
        return jsonify({'error': 'Parametr q (zapytanie) jest wymagany'}), 400
    
    normalized_query = indexer.normalize_text(query)
    
    with indexer.get_db() as conn:
        cursor = conn.execute("""
            SELECT f.id, f.document_id, f.content, f.liturgical_date,
                   d.title as document_title
            FROM fragments f
            JOIN documents d ON f.document_id = d.id
            WHERE f.search_text LIKE ?
            LIMIT ?
        """, (f'%{normalized_query}%', limit))
        
        results = []
        for row in cursor:
            # Znajdź dokładne miejsce wystąpienia
            content = row['content']
            lines = content.split('\n')
            matches = []
            
            for i, line in enumerate(lines):
                if query.lower() in line.lower():
                    start = max(0, i-2)
                    end = min(len(lines), i+3)
                    context = '\n'.join(lines[start:end])
                    matches.append({
                        'line': i,
                        'context': context
                    })
            
            results.append({
                'fragment_id': row['id'],
                'document': row['document_title'],
                'document_id': row['document_id'],
                'liturgical_date': row['liturgical_date'],
                'matches': matches[:3]  # Max 3 dopasowania per fragment
            })
    
    return jsonify({
        'query': query,
        'count': len(results),
        'results': results
    })

@app.route('/api/date/<path:date>')
def search_by_date(date):
    """Teksty na konkretny dzień liturgiczny"""
    with indexer.get_db() as conn:
        cursor = conn.execute("""
            SELECT f.id, f.document_id, f.content, f.liturgical_date,
                   d.title as document_title
            FROM fragments f
            JOIN documents d ON f.document_id = d.id
            WHERE f.liturgical_date LIKE ?
        """, (f'%{date}%',))
        
        results = []
        for row in cursor:
            results.append({
                'fragment_id': row['id'],
                'document': row['document_title'],
                'liturgical_date': row['liturgical_date'],
                'preview': row['content'][:500] + '...' if len(row['content']) > 500 else row['content']
            })
    
    return jsonify({
        'date': date,
        'count': len(results),
        'results': results
    })

@app.route('/api/verse/<book>/<int:chapter>/<int:verse>')
def search_by_verse(book, chapter, verse):
    """Komentarze do konkretnego wersetu"""
    with indexer.get_db() as conn:
        cursor = conn.execute("""
            SELECT DISTINCT f.id, f.content, d.title as document_title,
                   r.ref_text
            FROM biblical_refs r
            JOIN fragments f ON r.fragment_id = f.id
            JOIN documents d ON f.document_id = d.id
            WHERE r.book LIKE ? AND r.chapter = ? 
            AND r.verse_start <= ? AND (r.verse_end >= ? OR r.verse_end IS NULL)
        """, (f'%{book}%', chapter, verse, verse))
        
        results = []
        for row in cursor:
            results.append({
                'fragment_id': row['id'],
                'document': row['document_title'],
                'reference': row['ref_text'],
                'commentary': row['content']
            })
    
    return jsonify({
        'reference': f'{book} {chapter},{verse}',
        'count': len(results),
        'results': results
    })

@app.route('/api/topic/<topic>')
def search_by_topic(topic):
    """Teksty na dany temat"""
    with indexer.get_db() as conn:
        cursor = conn.execute("""
            SELECT f.id, f.content, d.title as document_title,
                   t.weight
            FROM topics t
            JOIN fragments f ON t.fragment_id = f.id
            JOIN documents d ON f.document_id = d.id
            WHERE t.topic LIKE ?
            ORDER BY t.weight DESC
            LIMIT 20
        """, (f'%{topic}%',))
        
        results = []
        for row in cursor:
            results.append({
                'fragment_id': row['id'],
                'document': row['document_title'],
                'relevance': row['weight'],
                'preview': row['content'][:500] + '...' if len(row['content']) > 500 else row['content']
            })
    
    return jsonify({
        'topic': topic,
        'count': len(results),
        'results': results
    })

@app.route('/api/document/<doc_id>')
def get_document(doc_id):
    """Pobierz cały dokument"""
    with indexer.get_db() as conn:
        # Pobierz info o dokumencie
        doc = conn.execute("""
            SELECT * FROM documents WHERE id = ?
        """, (doc_id,)).fetchone()
        
        if not doc:
            return jsonify({'error': 'Dokument nie znaleziony'}), 404
        
        # Pobierz wszystkie fragmenty
        cursor = conn.execute("""
            SELECT * FROM fragments 
            WHERE document_id = ?
            ORDER BY section_number
        """, (doc_id,))
        
        fragments = []
        for row in cursor:
            fragments.append({
                'section': row['section_number'],
                'content': row['content'],
                'liturgical_date': row['liturgical_date']
            })
    
    return jsonify({
        'document_id': doc['id'],
        'title': doc['title'],
        'word_count': doc['word_count'],
        'fragments_count': len(fragments),
        'fragments': fragments
    })

@app.route('/api/stats')
def stats():
    """Statystyki bazy danych"""
    with indexer.get_db() as conn:
        stats = {}
        
        # Liczba dokumentów
        stats['documents'] = conn.execute("SELECT COUNT(*) as cnt FROM documents").fetchone()['cnt']
        
        # Liczba fragmentów
        stats['fragments'] = conn.execute("SELECT COUNT(*) as cnt FROM fragments").fetchone()['cnt']
        
        # Całkowita liczba słów
        stats['total_words'] = conn.execute("SELECT SUM(word_count) as sum FROM documents").fetchone()['sum']
        
        # Liczba odniesień biblijnych
        stats['biblical_refs'] = conn.execute("SELECT COUNT(*) as cnt FROM biblical_refs").fetchone()['cnt']
        
        # Top 10 tematów
        cursor = conn.execute("""
            SELECT topic, COUNT(*) as cnt, AVG(weight) as avg_weight
            FROM topics
            GROUP BY topic
            ORDER BY cnt DESC
            LIMIT 10
        """)
        
        stats['top_topics'] = [
            {'topic': row['topic'], 'count': row['cnt'], 'avg_weight': row['avg_weight']}
            for row in cursor
        ]
    
    return jsonify(stats)

@app.route('/api/index', methods=['POST'])
def index_documents():
    """Endpoint do indeksowania dokumentów (chroniony hasłem)"""
    # Sprawdź hasło
    password = request.json.get('password')
    if password != os.environ.get('ADMIN_PASSWORD', 'your-secret-password'):
        return jsonify({'error': 'Unauthorized'}), 401
    
    documents = request.json.get('documents', [])
    
    for doc in documents:
        indexer.index_document(
            doc['id'],
            doc['title'],
            doc['content'],
            doc.get('original_file')
        )
    
    return jsonify({
        'status': 'success',
        'indexed': len(documents)
    })

# ===== URUCHOMIENIE =====

if __name__ == '__main__':
    print("""
    ╔═══════════════════════════════════════════╗
    ║   PROFESJONALNY SERWER TEKSTÓW BIBLIJNYCH  ║
    ╚═══════════════════════════════════════════╝
    
    🚀 Uruchamiam serwer na: http://localhost:5000
    
    📝 Przykładowe zapytania:
       http://localhost:5000/api/search?q=miłosierdzie
       http://localhost:5000/api/date/3 grudnia
       http://localhost:5000/api/verse/Mt/5/1
    """)
    
    app.run(host='0.0.0.0', port=5000, debug=True)
