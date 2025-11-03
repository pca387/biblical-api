#!/usr/bin/env python3
"""
Biblical Knowledge Base API Server - wersja dla Render.com
"""

import os
import sqlite3
import json
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from pathlib import Path

app = Flask(__name__)
# Włącz CORS dla wszystkich domen (potrzebne dla Claude)
CORS(app, origins="*")

# Ścieżka do bazy danych - używamy lokalnej ścieżki
DB_PATH = "biblical_index.db"

def get_db_connection():
    """Utwórz połączenie z bazą danych"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def home():
    """Strona główna z dokumentacją API"""
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Biblical Knowledge Base API</title>
        <style>
            body { font-family: Arial, sans-serif; margin: 40px; background: #f5f5f5; }
            .container { max-width: 800px; margin: 0 auto; background: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1); }
            h1 { color: #333; }
            .endpoint { background: #f0f0f0; padding: 10px; margin: 10px 0; border-radius: 5px; }
            .method { color: #007bff; font-weight: bold; }
            code { background: #e9ecef; padding: 2px 6px; border-radius: 3px; }
            .status { color: green; font-weight: bold; }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>📖 Biblical Knowledge Base API</h1>
            <p class="status">✅ Status: Online</p>
            <p>API z bazą 31 tekstów biblijnych. Możesz przeszukiwać i przeglądać dokumenty.</p>
            
            <h2>Dostępne endpointy:</h2>
            
            <div class="endpoint">
                <span class="method">GET</span> <code>/api/search?q=słowo</code>
                <p>Wyszukiwanie w tekstach (np. ?q=miłość)</p>
            </div>
            
            <div class="endpoint">
                <span class="method">GET</span> <code>/api/documents</code>
                <p>Lista wszystkich dokumentów</p>
            </div>
            
            <div class="endpoint">
                <span class="method">GET</span> <code>/api/document/{id}</code>
                <p>Pobierz konkretny dokument</p>
            </div>
            
            <div class="endpoint">
                <span class="method">GET</span> <code>/api/stats</code>
                <p>Statystyki bazy danych</p>
            </div>
            
            <div class="endpoint">
                <span class="method">GET</span> <code>/api/health</code>
                <p>Status serwera (dla monitoringu)</p>
            </div>
        </div>
    </body>
    </html>
    '''

@app.route('/api/search')
def search():
    """Wyszukiwanie w tekstach"""
    query = request.args.get('q', '')
    
    if not query:
        return jsonify({'error': 'Brak parametru wyszukiwania (q)'}), 400
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Wyszukiwanie w tytułach i treściach
        cursor.execute('''
            SELECT id, title, content,
                   SUBSTR(content, MAX(1, INSTR(LOWER(content), LOWER(?)) - 100), 300) as snippet
            FROM documents 
            WHERE LOWER(title) LIKE ? OR LOWER(content) LIKE ?
            LIMIT 20
        ''', (query, f'%{query.lower()}%', f'%{query.lower()}%'))
        
        results = []
        for row in cursor.fetchall():
            results.append({
                'id': row['id'],
                'title': row['title'],
                'snippet': row['snippet'] + '...' if row['snippet'] else 'Brak podglądu'
            })
        
        conn.close()
        return jsonify({
            'query': query,
            'results_count': len(results),
            'results': results
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/documents')
def get_documents():
    """Pobierz listę wszystkich dokumentów"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT id, title, LENGTH(content) as content_length FROM documents ORDER BY id')
        
        documents = []
        for row in cursor.fetchall():
            documents.append({
                'id': row['id'],
                'title': row['title'],
                'content_length': row['content_length']
            })
        
        conn.close()
        return jsonify({
            'total_documents': len(documents),
            'documents': documents
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/document/<int:doc_id>')
def get_document(doc_id):
    """Pobierz konkretny dokument"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM documents WHERE id = ?', (doc_id,))
        row = cursor.fetchone()
        
        if not row:
            conn.close()
            return jsonify({'error': 'Dokument nie znaleziony'}), 404
        
        document = {
            'id': row['id'],
            'title': row['title'],
            'content': row['content'],
            'created_at': row['created_at']
        }
        
        conn.close()
        return jsonify(document)
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats')
def get_stats():
    """Statystyki bazy danych"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Liczba dokumentów
        cursor.execute('SELECT COUNT(*) as doc_count FROM documents')
        doc_count = cursor.fetchone()['doc_count']
        
        # Całkowita długość tekstów
        cursor.execute('SELECT SUM(LENGTH(content)) as total_chars FROM documents')
        total_chars = cursor.fetchone()['total_chars']
        
        # Średnia długość dokumentu
        avg_length = total_chars // doc_count if doc_count > 0 else 0
        
        # Najkrótszy i najdłuższy dokument
        cursor.execute('''
            SELECT 
                MIN(LENGTH(content)) as min_length,
                MAX(LENGTH(content)) as max_length
            FROM documents
        ''')
        row = cursor.fetchone()
        
        conn.close()
        return jsonify({
            'total_documents': doc_count,
            'total_characters': total_chars,
            'average_document_length': avg_length,
            'shortest_document': row['min_length'],
            'longest_document': row['max_length']
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/health')
def health_check():
    """Endpoint dla monitoringu (Render health checks)"""
    try:
        # Sprawdź czy baza danych jest dostępna
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM documents')
        count = cursor.fetchone()[0]
        conn.close()
        
        return jsonify({
            'status': 'healthy',
            'database': 'connected',
            'documents_count': count
        })
    except Exception as e:
        return jsonify({
            'status': 'unhealthy',
            'error': str(e)
        }), 503

if __name__ == '__main__':
    # Port z zmiennej środowiskowej (Render) lub domyślny 5001
    port = int(os.environ.get('PORT', 5001))
    
    # Sprawdź czy baza istnieje
    if not os.path.exists(DB_PATH):
        print(f"⚠️  UWAGA: Baza danych {DB_PATH} nie została znaleziona!")
        print("Upewnij się, że plik biblical_index.db jest w tym samym folderze co serwer.")
    else:
        print(f"✅ Baza danych {DB_PATH} znaleziona")
    
    # Uruchom serwer
    print(f"🚀 Uruchamianie serwera na porcie {port}...")
    app.run(host='0.0.0.0', port=port, debug=False)
