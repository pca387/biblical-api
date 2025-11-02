#!/usr/bin/env python3
"""
Uproszczony serwer API tekstów biblijnych
Bez skomplikowanego parsowania - działa stabilnie
"""

from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
import sqlite3
from contextlib import contextmanager
import os

app = Flask(__name__)
CORS(app)

# ===== BAZA DANYCH =====

@contextmanager
def get_db():
    conn = sqlite3.connect('biblical_index.db')
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

# ===== API ENDPOINTS =====

@app.route('/')
def home():
    """Strona główna z dokumentacją"""
    return render_template_string("""
<!DOCTYPE html>
<html>
<head>
    <title>📚 API Tekstów Biblijnych</title>
    <style>
        body { font-family: Arial; max-width: 1000px; margin: 0 auto; padding: 20px; }
        h1 { color: #2c3e50; }
        .endpoint { background: #f4f4f4; padding: 15px; margin: 15px 0; border-radius: 5px; }
        code { background: #e8e8e8; padding: 3px 8px; border-radius: 3px; }
        .example { color: #27ae60; text-decoration: none; }
        .example:hover { text-decoration: underline; }
    </style>
</head>
<body>
    <h1>📚 API Tekstów Biblijnych</h1>
    <p>Prosta baza 31 dokumentów teologicznych.</p>
    
    <h2>🔍 Dostępne zapytania:</h2>
    
    <div class="endpoint">
        <h3>Wyszukiwanie tekstowe</h3>
        <code>GET /api/search?q=słowo</code>
        <p>Szuka podanego słowa we wszystkich dokumentach</p>
        <p>Przykład: <a class="example" href="/api/search?q=miłosierdzie">/api/search?q=miłosierdzie</a></p>
    </div>
    
    <div class="endpoint">
        <h3>Lista dokumentów</h3>
        <code>GET /api/documents</code>
        <p>Zwraca listę wszystkich dokumentów</p>
        <p><a class="example" href="/api/documents">/api/documents</a></p>
    </div>
    
    <div class="endpoint">
        <h3>Pobierz dokument</h3>
        <code>GET /api/document/{id}</code>
        <p>Zwraca cały dokument</p>
        <p>Przykład: <a class="example" href="/api/document/rok_a_karmie_was">/api/document/rok_a_karmie_was</a></p>
    </div>
    
    <div class="endpoint">
        <h3>Statystyki</h3>
        <code>GET /api/stats</code>
        <p>Statystyki bazy danych</p>
        <p><a class="example" href="/api/stats">/api/stats</a></p>
    </div>
    
    <h2>💡 Jak używać w Claude:</h2>
    <blockquote>
        "Sprawdź na https://twoj-serwer.onrender.com/api/search?q=nawrócenie"
    </blockquote>
</body>
</html>
    """)

@app.route('/api/search')
def search():
    """Wyszukiwanie w bazie"""
    query = request.args.get('q', '').strip()
    
    if not query:
        return jsonify({'error': 'Brak parametru q (zapytanie)'}), 400
    
    # Normalizuj zapytanie
    query_lower = query.lower()
    
    with get_db() as conn:
        cursor = conn.execute("""
            SELECT f.*, d.title as document_title
            FROM fragments f
            JOIN documents d ON f.document_id = d.id
            WHERE f.search_text LIKE ?
            LIMIT 20
        """, (f'%{query_lower}%',))
        
        results = []
        for row in cursor:
            # Znajdź kontekst
            content = row['content']
            lines = content.split('\n')
            
            # Znajdź linie z zapytaniem
            matching_lines = []
            for i, line in enumerate(lines):
                if query_lower in line.lower():
                    start = max(0, i-2)
                    end = min(len(lines), i+3)
                    context = '\n'.join(lines[start:end])
                    matching_lines.append({
                        'line_number': i,
                        'context': context[:500]
                    })
                    if len(matching_lines) >= 3:
                        break
            
            if matching_lines:
                results.append({
                    'document_id': row['document_id'],
                    'document_title': row['document_title'],
                    'fragment_id': row['id'],
                    'matches': matching_lines
                })
    
    return jsonify({
        'query': query,
        'count': len(results),
        'results': results
    })

@app.route('/api/documents')
def list_documents():
    """Lista wszystkich dokumentów"""
    with get_db() as conn:
        cursor = conn.execute("""
            SELECT id, title, word_count 
            FROM documents 
            ORDER BY title
        """)
        
        documents = []
        for row in cursor:
            documents.append({
                'id': row['id'],
                'title': row['title'],
                'word_count': row['word_count']
            })
    
    return jsonify({
        'count': len(documents),
        'documents': documents
    })

@app.route('/api/document/<doc_id>')
def get_document(doc_id):
    """Pobierz cały dokument"""
    with get_db() as conn:
        # Info o dokumencie
        doc = conn.execute("""
            SELECT * FROM documents WHERE id = ?
        """, (doc_id,)).fetchone()
        
        if not doc:
            return jsonify({'error': 'Dokument nie znaleziony'}), 404
        
        # Fragmenty dokumentu
        cursor = conn.execute("""
            SELECT content, section_number 
            FROM fragments 
            WHERE document_id = ?
            ORDER BY section_number
        """, (doc_id,))
        
        fragments = []
        full_text = []
        for row in cursor:
            fragments.append({
                'section': row['section_number'],
                'preview': row['content'][:200] + '...' if len(row['content']) > 200 else row['content']
            })
            full_text.append(row['content'])
    
    return jsonify({
        'document_id': doc['id'],
        'title': doc['title'],
        'word_count': doc['word_count'],
        'fragments_count': len(fragments),
        'fragments': fragments,
        'full_text': '\n\n'.join(full_text)
    })

@app.route('/api/stats')
def stats():
    """Statystyki bazy"""
    with get_db() as conn:
        stats = {}
        
        # Liczba dokumentów
        stats['documents'] = conn.execute(
            "SELECT COUNT(*) as cnt FROM documents"
        ).fetchone()['cnt']
        
        # Liczba fragmentów
        stats['fragments'] = conn.execute(
            "SELECT COUNT(*) as cnt FROM fragments"
        ).fetchone()['cnt']
        
        # Całkowita liczba słów
        stats['total_words'] = conn.execute(
            "SELECT SUM(word_count) as sum FROM documents"
        ).fetchone()['sum'] or 0
        
        # Top 10 dokumentów
        cursor = conn.execute("""
            SELECT title, word_count 
            FROM documents 
            ORDER BY word_count DESC 
            LIMIT 10
        """)
        
        stats['largest_documents'] = [
            {'title': row['title'], 'words': row['word_count']}
            for row in cursor
        ]
    
    return jsonify(stats)

# ===== URUCHOMIENIE =====

if __name__ == '__main__':
    # Sprawdź czy baza istnieje
    if not os.path.exists('biblical_index.db'):
        print("❌ Brak bazy danych!")
        print("Najpierw uruchom: python deploy_fixed.py")
    else:
        print("""
    ╔═══════════════════════════════════════╗
    ║   SERWER API TEKSTÓW BIBLIJNYCH        ║
    ╚═══════════════════════════════════════╝
    
    🚀 Serwer uruchomiony: http://localhost:5000
    
    📝 Testowe zapytania:
       http://localhost:5000/api/search?q=miłość
       http://localhost:5000/api/documents
       http://localhost:5000/api/stats
    
    Naciśnij Ctrl+C aby zatrzymać
        """)
        
        app.run(host='0.0.0.0', port=5001, debug=True)
