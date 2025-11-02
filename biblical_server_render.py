#!/usr/bin/env python3
"""
Biblical Knowledge API Server - Production Version for Render.com
Serwer API do obsługi bazy wiedzy biblijnej
"""

import os
import sqlite3
import json
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from datetime import datetime

app = Flask(__name__)

# Konfiguracja CORS - pozwala na zapytania z Claude i innych źródeł
CORS(app, origins=["*"])

# Ścieżka do bazy danych
DATABASE_PATH = os.environ.get('DATABASE_PATH', 'biblical_index.db')

def get_db_connection():
    """Tworzy połączenie z bazą danych"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def home():
    """Strona główna z informacjami o API"""
    return jsonify({
        'service': 'Biblical Knowledge API',
        'version': '1.0',
        'status': 'active',
        'endpoints': {
            '/api/search': 'GET - Wyszukiwanie w dokumentach (parametr: q)',
            '/api/documents': 'GET - Lista wszystkich dokumentów',
            '/api/document/<id>': 'GET - Pobierz konkretny dokument',
            '/api/stats': 'GET - Statystyki bazy danych',
            '/health': 'GET - Health check endpoint'
        },
        'total_documents': get_document_count(),
        'server_time': datetime.now().isoformat()
    })

@app.route('/health')
def health():
    """Health check endpoint dla Render.com"""
    try:
        conn = get_db_connection()
        conn.execute('SELECT 1')
        conn.close()
        return jsonify({'status': 'healthy', 'database': 'connected'}), 200
    except Exception as e:
        return jsonify({'status': 'unhealthy', 'error': str(e)}), 503

@app.route('/api/search')
def search():
    """Wyszukiwanie w dokumentach"""
    query = request.args.get('q', '').strip()
    
    if not query:
        return jsonify({'error': 'Parametr q (zapytanie) jest wymagany'}), 400
    
    if len(query) < 2:
        return jsonify({'error': 'Zapytanie musi mieć minimum 2 znaki'}), 400
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # Wyszukiwanie w tytułach i treści
        sql_query = """
        SELECT id, title, content, 
               SUBSTR(content, 
                      MAX(1, INSTR(LOWER(content), LOWER(?)) - 100),
                      300) as snippet
        FROM documents 
        WHERE LOWER(title) LIKE LOWER('%' || ? || '%') 
           OR LOWER(content) LIKE LOWER('%' || ? || '%')
        ORDER BY 
            CASE 
                WHEN LOWER(title) LIKE LOWER('%' || ? || '%') THEN 0 
                ELSE 1 
            END,
            LENGTH(content) DESC
        LIMIT 20
        """
        
        cursor.execute(sql_query, (query, query, query, query))
        results = []
        
        for row in cursor.fetchall():
            snippet = row['snippet']
            # Podświetlenie szukanego tekstu
            import re
            pattern = re.compile(re.escape(query), re.IGNORECASE)
            highlighted = pattern.sub(f'**{query.upper()}**', snippet)
            
            results.append({
                'id': row['id'],
                'title': row['title'],
                'snippet': highlighted + '...',
                'content_length': len(row['content'])
            })
        
        conn.close()
        
        return jsonify({
            'query': query,
            'results_count': len(results),
            'results': results
        })
        
    except Exception as e:
        return jsonify({'error': f'Błąd bazy danych: {str(e)}'}), 500

@app.route('/api/documents')
def list_documents():
    """Lista wszystkich dokumentów"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, title, LENGTH(content) as content_length,
                   SUBSTR(content, 1, 200) as preview
            FROM documents 
            ORDER BY title
        """)
        
        documents = []
        for row in cursor.fetchall():
            documents.append({
                'id': row['id'],
                'title': row['title'],
                'content_length': row['content_length'],
                'preview': row['preview'] + '...'
            })
        
        conn.close()
        
        return jsonify({
            'total': len(documents),
            'documents': documents
        })
        
    except Exception as e:
        return jsonify({'error': f'Błąd bazy danych: {str(e)}'}), 500

@app.route('/api/document/<int:doc_id>')
def get_document(doc_id):
    """Pobierz konkretny dokument"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, title, content
            FROM documents 
            WHERE id = ?
        """, (doc_id,))
        
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return jsonify({
                'id': row['id'],
                'title': row['title'],
                'content': row['content'],
                'content_length': len(row['content'])
            })
        else:
            return jsonify({'error': 'Dokument nie znaleziony'}), 404
            
    except Exception as e:
        return jsonify({'error': f'Błąd bazy danych: {str(e)}'}), 500

@app.route('/api/stats')
def stats():
    """Statystyki bazy danych"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        stats_data = {}
        
        # Liczba dokumentów
        cursor.execute("SELECT COUNT(*) as count FROM documents")
        stats_data['total_documents'] = cursor.fetchone()['count']
        
        # Całkowita długość tekstów
        cursor.execute("SELECT SUM(LENGTH(content)) as total FROM documents")
        stats_data['total_characters'] = cursor.fetchone()['total']
        
        # Średnia długość dokumentu
        cursor.execute("SELECT AVG(LENGTH(content)) as avg FROM documents")
        stats_data['average_document_length'] = int(cursor.fetchone()['avg'])
        
        # Najdłuższy i najkrótszy dokument
        cursor.execute("""
            SELECT title, LENGTH(content) as length 
            FROM documents 
            ORDER BY length DESC 
            LIMIT 1
        """)
        longest = cursor.fetchone()
        stats_data['longest_document'] = {
            'title': longest['title'],
            'length': longest['length']
        }
        
        cursor.execute("""
            SELECT title, LENGTH(content) as length 
            FROM documents 
            ORDER BY length ASC 
            LIMIT 1
        """)
        shortest = cursor.fetchone()
        stats_data['shortest_document'] = {
            'title': shortest['title'],
            'length': shortest['length']
        }
        
        conn.close()
        
        return jsonify(stats_data)
        
    except Exception as e:
        return jsonify({'error': f'Błąd bazy danych: {str(e)}'}), 500

def get_document_count():
    """Pomocnicza funkcja do liczenia dokumentów"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) as count FROM documents")
        count = cursor.fetchone()['count']
        conn.close()
        return count
    except:
        return 0

# Obsługa błędów 404
@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint nie znaleziony'}), 404

# Obsługa błędów 500
@app.errorhandler(500)
def internal_error(error):
    return jsonify({'error': 'Wewnętrzny błąd serwera'}), 500

if __name__ == '__main__':
    # Port z zmiennej środowiskowej (Render) lub domyślny 5001
    port = int(os.environ.get('PORT', 5001))
    
    # W produkcji (Render) debug=False
    debug_mode = os.environ.get('FLASK_ENV', 'development') == 'development'
    
    print(f"🚀 Starting Biblical Knowledge API Server")
    print(f"📊 Database: {DATABASE_PATH}")
    print(f"🌐 Port: {port}")
    print(f"🔧 Debug: {debug_mode}")
    
    # Uruchom serwer
    app.run(
        host='0.0.0.0',  # Nasłuchuj na wszystkich interfejsach
        port=port,
        debug=debug_mode
    )
