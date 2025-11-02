#!/usr/bin/env python3
"""
Automatyczny konwerter bazy wiedzy biblijnej
Pobiera pliki HTML, konwertuje do TXT i dzieli na fragmenty
"""

import os
import re
import json
import time
import requests
from bs4 import BeautifulSoup
from typing import List, Dict, Tuple
import html2text

class BiblicalKnowledgeProcessor:
    def __init__(self, base_url="https://melodic-souffle-f14124.netlify.app"):
        self.base_url = base_url
        self.output_dir = "biblical_knowledge_txt"
        self.fragments_dir = "biblical_fragments"
        self.max_words_per_fragment = 12000  # Około 15k tokenów
        self.setup_directories()
        
    def setup_directories(self):
        """Tworzy katalogi na pliki wyjściowe"""
        for dir_name in [self.output_dir, self.fragments_dir]:
            if not os.path.exists(dir_name):
                os.makedirs(dir_name)
                print(f"✓ Utworzono katalog: {dir_name}")
    
    def fetch_index(self):
        """Pobiera listę dostępnych plików z indeksu"""
        print("\n📚 Pobieranie indeksu...")
        url = f"{self.base_url}/ai_index.html"
        response = requests.get(url)
        response.raise_for_status()
        
        # Szukamy JSON w HTML
        soup = BeautifulSoup(response.text, 'html.parser')
        scripts = soup.find_all('script')
        
        for script in scripts:
            if script.string and 'const files' in script.string:
                # Ekstraktujemy JSON z kodu JavaScript
                match = re.search(r'const files = (\[.*?\]);', script.string, re.DOTALL)
                if match:
                    files_json = match.group(1)
                    files = json.loads(files_json)
                    print(f"✓ Znaleziono {len(files)} dokumentów w indeksie")
                    
                    # Pokaż statystyki formatów
                    formats = {}
                    for f in files:
                        ext = f.get('original', '').split('.')[-1].lower()
                        formats[ext] = formats.get(ext, 0) + 1
                    
                    print(f"📊 Formaty źródłowe:")
                    for fmt, count in formats.items():
                        if fmt:
                            print(f"   • {fmt.upper()}: {count} plików")
                    
                    return files
        
        # Alternatywna metoda - bezpośrednie parsowanie JSON z pre tag
        pre_tags = soup.find_all('pre')
        for pre in pre_tags:
            try:
                files = json.loads(pre.text)
                if isinstance(files, list) and len(files) > 0:
                    print(f"✓ Znaleziono {len(files)} dokumentów w indeksie")
                    return files
            except:
                continue
                
        raise ValueError("Nie udało się znaleźć listy plików w indeksie")
    
    def clean_html(self, html_content):
        """Czyści HTML i konwertuje do tekstu"""
        # Inicjalizacja konwertera HTML do Markdown
        h = html2text.HTML2Text()
        h.ignore_links = False
        h.ignore_images = True
        h.ignore_emphasis = False
        h.body_width = 0  # Bez zawijania linii
        h.unicode_snob = True
        
        # Konwersja HTML do Markdown
        text = h.handle(html_content)
        
        # Dodatkowe czyszczenie
        text = re.sub(r'\n{3,}', '\n\n', text)  # Usuń nadmiarowe puste linie
        text = re.sub(r' +', ' ', text)  # Usuń nadmiarowe spacje
        
        return text.strip()
    
    def download_file(self, file_info: Dict) -> Tuple[str, str]:
        """Pobiera pojedynczy plik HTML i konwertuje do tekstu"""
        file_path = file_info['file']
        url = f"{self.base_url}/{file_path}"
        
        print(f"  ↓ Pobieranie: {file_info['title']}")
        
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            # Parsowanie HTML
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Usuń skrypty i style
            for script in soup(["script", "style"]):
                script.decompose()
            
            # Konwertuj do tekstu
            text_content = self.clean_html(str(soup))
            
            # Dodaj metadane na początku
            metadata = f"""===== DOKUMENT =====
Tytuł: {file_info['title']}
ID: {file_info['id']}
Oryginalny plik: {file_info.get('original', 'N/A')}
Liczba słów: {file_info.get('words', 'N/A')}
{'='*50}

"""
            
            return file_info['id'], metadata + text_content
            
        except Exception as e:
            print(f"    ⚠ Błąd przy pobieraniu {file_info['title']}: {e}")
            return None, None
    
    def split_into_fragments(self, text: str, doc_id: str) -> List[str]:
        """Dzieli tekst na fragmenty o odpowiedniej wielkości"""
        # Dzielimy na akapity
        paragraphs = text.split('\n\n')
        
        fragments = []
        current_fragment = []
        current_word_count = 0
        
        for para in paragraphs:
            para_words = len(para.split())
            
            if current_word_count + para_words > self.max_words_per_fragment:
                if current_fragment:
                    # Zapisz obecny fragment
                    fragment_text = '\n\n'.join(current_fragment)
                    fragments.append(fragment_text)
                    current_fragment = []
                    current_word_count = 0
            
            current_fragment.append(para)
            current_word_count += para_words
        
        # Dodaj ostatni fragment
        if current_fragment:
            fragment_text = '\n\n'.join(current_fragment)
            fragments.append(fragment_text)
        
        return fragments
    
    def save_fragments(self, text: str, doc_id: str):
        """Zapisuje podzielony dokument jako fragmenty"""
        fragments = self.split_into_fragments(text, doc_id)
        
        saved_files = []
        for i, fragment in enumerate(fragments, 1):
            filename = f"{doc_id}_part_{i:03d}.txt"
            filepath = os.path.join(self.fragments_dir, filename)
            
            # Dodaj nagłówek do każdego fragmentu
            header = f"""===== FRAGMENT {i}/{len(fragments)} =====
Dokument: {doc_id}
Część: {i} z {len(fragments)}
{'='*50}

"""
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(header + fragment)
            
            saved_files.append(filename)
            
        return saved_files
    
    def process_all(self):
        """Główna funkcja przetwarzająca całą bazę wiedzy"""
        print("\n🚀 Rozpoczynam przetwarzanie bazy wiedzy biblijnej...")
        
        # Pobierz indeks
        files = self.fetch_index()
        
        # Zapisz indeks lokalnie
        with open('index_backup.json', 'w', encoding='utf-8') as f:
            json.dump(files, f, ensure_ascii=False, indent=2)
        print("✓ Zapisano kopię indeksu")
        
        # Statystyki
        stats = {
            'total_files': len(files),
            'processed': 0,
            'failed': 0,
            'total_fragments': 0,
            'files_info': []
        }
        
        print(f"\n📥 Pobieranie {len(files)} plików...")
        
        for file_info in files:
            doc_id, text_content = self.download_file(file_info)
            
            if text_content:
                # Zapisz pełny plik
                full_file_path = os.path.join(self.output_dir, f"{doc_id}.txt")
                with open(full_file_path, 'w', encoding='utf-8') as f:
                    f.write(text_content)
                
                # Podziel na fragmenty
                fragment_files = self.save_fragments(text_content, doc_id)
                
                stats['processed'] += 1
                stats['total_fragments'] += len(fragment_files)
                stats['files_info'].append({
                    'id': doc_id,
                    'title': file_info['title'],
                    'fragments': len(fragment_files),
                    'words': file_info.get('words', 0)
                })
                
                print(f"    ✓ Zapisano: {len(fragment_files)} fragmentów")
            else:
                stats['failed'] += 1
            
            # Małe opóźnienie między żądaniami
            time.sleep(0.5)
        
        # Zapisz statystyki
        with open('processing_stats.json', 'w', encoding='utf-8') as f:
            json.dump(stats, f, ensure_ascii=False, indent=2)
        
        # Podsumowanie
        print("\n" + "="*60)
        print("📊 PODSUMOWANIE:")
        print(f"  • Pliki przetworzone: {stats['processed']}/{stats['total_files']}")
        print(f"  • Błędy: {stats['failed']}")
        print(f"  • Utworzono fragmentów: {stats['total_fragments']}")
        print(f"  • Średnio fragmentów/plik: {stats['total_fragments']/max(stats['processed'], 1):.1f}")
        print(f"\n✅ Pliki gotowe do wgrania znajdują się w:")
        print(f"  • Pełne dokumenty: ./{self.output_dir}/")
        print(f"  • Pofragmentowane: ./{self.fragments_dir}/")
        print("="*60)
        
        return stats

def main():
    """Główna funkcja uruchamiająca"""
    processor = BiblicalKnowledgeProcessor()
    
    print("""
╔════════════════════════════════════════════════╗
║   AUTOMATYCZNY KONWERTER BAZY WIEDZY BIBLIJNEJ ║
╚════════════════════════════════════════════════╝
    """)
    
    try:
        stats = processor.process_all()
        
        # Generuj instrukcje dla użytkownika
        print("\n📋 INSTRUKCJA WGRYWANIA DO PROJEKTU CLAUDE:")
        print("1. Otwórz Projekt Claude w przeglądarce")
        print("2. Przejdź do zakładki 'Knowledge' (Wiedza)")
        print("3. Kliknij 'Add content' (Dodaj treść)")
        print("4. Wybierz pliki z katalogu 'biblical_fragments'")
        print("5. Wgraj partiami po 5-10 plików")
        print("6. Poczekaj na przetworzenie każdej partii")
        print("\nℹ️  Sugerowane podejście:")
        print("   - Zacznij od najważniejszych dokumentów")
        print("   - Monitoruj limit tokenów w projekcie")
        print("   - Testuj po każdej partii czy Claude poprawnie odpowiada")
        
    except Exception as e:
        print(f"\n❌ Błąd krytyczny: {e}")
        raise

if __name__ == "__main__":
    main()
