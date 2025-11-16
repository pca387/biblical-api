#!/usr/bin/env python3
"""
Biblical API - główny plik aplikacji z naprawionym robots.txt
"""

import os
import sqlite3
from flask import Flask, request, jsonify, Response
from flask_cors import CORS

app = Flask(__name__)
CORS(app, origins="*", methods=["GET", "POST", "OPTIONS"])

DB_PATH = "biblical_index.db"

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# KRYTYCZNE: Serwuj robots.txt JAKO PIERWSZY ENDPOINT
@app.route('/robots.txt', methods=['GET'])
def serve_robots():
    """Serwuj robots.txt który pozwala na wszystko"""
    robots_content = """User-agent: *
Allow: /

User-agent: Claude-Web
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: Anthropic
Allow: /

User-agent: CCBot
Allow: /

User-agent: GPTBot
Allow: /

Crawl-delay: 0
"""
    return Response(robots_content, mimetype='text/plain', headers={
        'Cache-Control': 'public, max-age=0',
        'X-Robots-Tag': 'all'
    })

@app.route('/')
def home():
    return '''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Biblical API</title>
        <meta name="robots" content="index, follow, all">
    </head>
    <body>
        <h1>📖 Biblical Knowledge Base API</h1>
        <p>✅ Status: Online | ✅ CORS: Enabled | ✅ Robots: Allowed</p>
        <p>API z bazą 31 tekstów biblijnych.</p>
        
        <h2>Endpointy:</h2>
        <ul>
            <li>GET /api/search?q=słowo - Wyszukiwanie</li>
            <li>GET /api/documents - Lista dokumentów</li>
            <li>GET /api/document/{id} - Konkretny dokument</li>
            <li>GET /api/stats - Statystyki</li>
            <li>GET /robots.txt - Polityka robotów (Allow all)</li>
        </ul>
    </body>
    </html>
    '''

@app.route('/api/search', methods=['GET', 'OPTIONS'])
def search():
    if request.method == 'OPTIONS':
        return '', 204
        
    query = request.args.get('q', '').strip()
    
    if not query:
        return jsonify({'error': 'Brak parametru q'}), 400
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, filename, 
                   snippet(documents_fts, 0, '<mark>', '</mark>', '...', 50) as content,
                   rank as score
            FROM documents_fts
            WHERE documents_fts MATCH ?
            ORDER BY rank
            LIMIT 20
        """, (query,))
        
        results = []
        for row in cursor:
            results.append({
                'id': row['id'],
                'filename': row['filename'],
                'content': row['content'],
                'score': abs(row['score'])
            })
        
        conn.close()
        return jsonify({
            'query': query,
            'total_results': len(results),
            'results': results
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/documents', methods=['GET', 'OPTIONS'])
def list_documents():
    if request.method == 'OPTIONS':
        return '', 204
        
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, filename, length(content) as size
            FROM documents
            ORDER BY id
        """)
        
        documents = []
        for row in cursor:
            documents.append({
                'id': row['id'],
                'filename': row['filename'],
                'size': row['size']
            })
        
        conn.close()
        return jsonify({
            'total': len(documents),
            'documents': documents
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/document/<int:doc_id>', methods=['GET', 'OPTIONS'])
def get_document(doc_id):
    if request.method == 'OPTIONS':
        return '', 204
        
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, filename, content
            FROM documents
            WHERE id = ?
        """, (doc_id,))
        
        row = cursor.fetchone()
        
        if not row:
            return jsonify({'error': f'Dokument {doc_id} nie istnieje'}), 404
        
        conn.close()
        return jsonify({
            'id': row['id'],
            'filename': row['filename'],
            'content': row['content']
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats', methods=['GET', 'OPTIONS'])
def stats():
    if request.method == 'OPTIONS':
        return '', 204
        
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) as count FROM documents")
        doc_count = cursor.fetchone()['count']
        
        cursor.execute("SELECT SUM(length(content)) as total FROM documents")
        total_size = cursor.fetchone()['total']
        
        conn.close()
        return jsonify({
            'total_documents': doc_count,
            'total_size': total_size,
            'api_version': '3.0',
            'cors_enabled': True,
            'robots_allowed': True
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Dodaj obsługę CORS preflight
@app.after_request
def after_request(response):
    response.headers['Access-Control-Allow-Origin'] = '*'
    response.headers['Access-Control-Allow-Methods'] = 'GET, POST, OPTIONS'
    response.headers['Access-Control-Allow-Headers'] = 'Content-Type'
    response.headers['X-Robots-Tag'] = 'all'
    return response

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5001))
    print(f"🚀 Starting server on port {port}")
    print(f"📖 Biblical API ready!")
    print(f"🤖 Robots.txt configured to ALLOW all bots")
    app.run(host='0.0.0.0', port=port, debug=False)
