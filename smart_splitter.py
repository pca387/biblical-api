#!/usr/bin/env python3
"""
Inteligentny podział tekstów biblijnych według kontekstu
Dzieli dokumenty zachowując spójność tematyczną
"""

import re
import os
import json
from typing import List, Tuple

class SmartBiblicalSplitter:
    def __init__(self):
        self.section_markers = [
            # Markery głównych sekcji
            r'^#{1,3}\s+',  # Nagłówki markdown
            r'^[IVX]+\.\s+',  # Numeracja rzymska
            r'^\d+\.\s+[A-Z]',  # Numeracja z dużą literą
            r'^(Niedziela|Poniedziałek|Wtorek|Środa|Czwartek|Piątek|Sobota)',
            r'^(Adwent|Wielki Post|Wielkanoc|Boże Narodzenie)',
            r'^(Ewangelia|Czytanie|Psalm|Komentarz|Homilia|Rozważanie)',
            r'^(Księga|List do|Dzieje|Apokalipsa)',
        ]
        
        self.verse_pattern = re.compile(r'([1-3]?\s*[A-Za-ząćęłńóśźżĄĆĘŁŃÓŚŹŻ]+)\s+(\d+)[,:]\s*(\d+(?:-\d+)?)')
        
    def detect_sections(self, text: str) -> List[Tuple[int, str]]:
        """Wykrywa naturalne podziały w tekście"""
        lines = text.split('\n')
        sections = []
        
        for i, line in enumerate(lines):
            for pattern in self.section_markers:
                if re.match(pattern, line.strip()):
                    sections.append((i, line.strip()))
                    break
        
        return sections
    
    def split_by_liturgical_days(self, text: str) -> List[str]:
        """Dzieli tekst według dni liturgicznych"""
        day_pattern = re.compile(
            r'^((?:Niedziela|Poniedziałek|Wtorek|Środa|Czwartek|Piątek|Sobota)'
            r'|(?:\d+\.?\s*(?:stycznia|lutego|marca|kwietnia|maja|czerwca|'
            r'lipca|sierpnia|września|października|listopada|grudnia)))',
            re.MULTILINE | re.IGNORECASE
        )
        
        matches = list(day_pattern.finditer(text))
        
        if not matches:
            return [text]
        
        fragments = []
        for i, match in enumerate(matches):
            start = match.start()
            end = matches[i+1].start() if i+1 < len(matches) else len(text)
            fragment = text[start:end].strip()
            if fragment:
                fragments.append(fragment)
        
        return fragments
    
    def estimate_tokens(self, text: str) -> int:
        """Szacuje liczbę tokenów (przybliżenie)"""
        # Dla polskiego tekstu: ~1.3 tokena na słowo
        words = len(text.split())
        return int(words * 1.3)
    
    def smart_split(self, text: str, max_tokens: int = 15000) -> List[str]:
        """Inteligentnie dzieli tekst zachowując kontekst"""
        
        # Najpierw spróbuj podzielić według dni liturgicznych
        daily_fragments = self.split_by_liturgical_days(text)
        
        final_fragments = []
        
        for fragment in daily_fragments:
            estimated_tokens = self.estimate_tokens(fragment)
            
            if estimated_tokens <= max_tokens:
                final_fragments.append(fragment)
            else:
                # Jeśli fragment jest za duży, podziel według sekcji
                sections = self.detect_sections(fragment)
                
                if sections:
                    # Dziel według wykrytych sekcji
                    current_chunk = []
                    current_size = 0
                    
                    lines = fragment.split('\n')
                    section_starts = [s[0] for s in sections]
                    section_starts.append(len(lines))
                    
                    for i in range(len(section_starts)-1):
                        section_text = '\n'.join(lines[section_starts[i]:section_starts[i+1]])
                        section_tokens = self.estimate_tokens(section_text)
                        
                        if current_size + section_tokens > max_tokens and current_chunk:
                            final_fragments.append('\n'.join(current_chunk))
                            current_chunk = [section_text]
                            current_size = section_tokens
                        else:
                            current_chunk.append(section_text)
                            current_size += section_tokens
                    
                    if current_chunk:
                        final_fragments.append('\n'.join(current_chunk))
                else:
                    # Jeśli nie ma sekcji, dziel po akapitach
                    paragraphs = fragment.split('\n\n')
                    current_chunk = []
                    current_size = 0
                    
                    for para in paragraphs:
                        para_tokens = self.estimate_tokens(para)
                        
                        if current_size + para_tokens > max_tokens and current_chunk:
                            final_fragments.append('\n\n'.join(current_chunk))
                            current_chunk = [para]
                            current_size = para_tokens
                        else:
                            current_chunk.append(para)
                            current_size += para_tokens
                    
                    if current_chunk:
                        final_fragments.append('\n\n'.join(current_chunk))
        
        return final_fragments
    
    def add_context_headers(self, fragments: List[str], doc_title: str) -> List[str]:
        """Dodaje nagłówki kontekstowe do fragmentów"""
        enhanced_fragments = []
        
        for i, fragment in enumerate(fragments, 1):
            # Wykryj główny temat fragmentu
            lines = fragment.split('\n')
            topic = "Fragment"
            
            for line in lines[:10]:  # Sprawdź pierwsze 10 linii
                if line.strip() and not line.startswith('='):
                    # Szukaj dat liturgicznych
                    date_match = re.search(r'(\d+\.?\s*\w+|\w+\s+\d+)', line)
                    if date_match:
                        topic = date_match.group(1)
                        break
                    # Szukaj dni tygodnia
                    day_match = re.search(r'(Niedziela|Poniedziałek|Wtorek|Środa|Czwartek|Piątek|Sobota)', line)
                    if day_match:
                        topic = day_match.group(1)
                        break
            
            header = f"""===== KONTEKST =====
Dokument: {doc_title}
Fragment: {i}/{len(fragments)}
Temat: {topic}
Szacowane tokeny: ~{self.estimate_tokens(fragment)}
{'='*50}

"""
            enhanced_fragments.append(header + fragment)
        
        return enhanced_fragments

def process_smart_split():
    """Przetwarza pliki używając inteligentnego podziału"""
    
    splitter = SmartBiblicalSplitter()
    
    input_dir = "biblical_knowledge_txt"
    output_dir = "biblical_smart_fragments"
    
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    
    print("🧠 Inteligentny podział tekstów biblijnych")
    print("="*50)
    
    if not os.path.exists(input_dir):
        print(f"❌ Brak katalogu {input_dir}")
        print("Najpierw uruchom główny skrypt konwersji!")
        return
    
    txt_files = [f for f in os.listdir(input_dir) if f.endswith('.txt')]
    
    if not txt_files:
        print(f"❌ Brak plików .txt w katalogu {input_dir}")
        return
    
    stats = {
        'processed': 0,
        'total_fragments': 0,
        'files': []
    }
    
    for filename in txt_files:
        filepath = os.path.join(input_dir, filename)
        doc_id = filename.replace('.txt', '')
        
        print(f"\n📖 Przetwarzanie: {doc_id}")
        
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Wyciągnij tytuł z metadanych
        title_match = re.search(r'Tytuł:\s*(.+)', content)
        title = title_match.group(1) if title_match else doc_id
        
        # Inteligentny podział
        fragments = splitter.smart_split(content)
        fragments = splitter.add_context_headers(fragments, title)
        
        # Zapisz fragmenty
        for i, fragment in enumerate(fragments, 1):
            out_filename = f"{doc_id}_smart_{i:03d}.txt"
            out_path = os.path.join(output_dir, out_filename)
            
            with open(out_path, 'w', encoding='utf-8') as f:
                f.write(fragment)
        
        print(f"  ✓ Utworzono {len(fragments)} inteligentnych fragmentów")
        
        stats['processed'] += 1
        stats['total_fragments'] += len(fragments)
        stats['files'].append({
            'id': doc_id,
            'title': title,
            'fragments': len(fragments)
        })
    
    # Zapisz statystyki
    with open(os.path.join(output_dir, 'smart_split_stats.json'), 'w', encoding='utf-8') as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)
    
    print("\n" + "="*50)
    print("✅ ZAKOŃCZONO INTELIGENTNY PODZIAŁ")
    print(f"  • Przetworzono plików: {stats['processed']}")
    print(f"  • Utworzono fragmentów: {stats['total_fragments']}")
    print(f"  • Średnio fragmentów/plik: {stats['total_fragments']/max(stats['processed'], 1):.1f}")
    print(f"\n📂 Pliki zapisane w: {output_dir}/")
    print("="*50)

if __name__ == "__main__":
    process_smart_split()
