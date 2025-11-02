#!/usr/bin/env python3
"""
Test czy serwer API działa poprawnie
"""

import requests
import json
import sys

def test_api(base_url="http://localhost:5000"):
    """Testuje wszystkie endpointy API"""
    
    print(f"""
    ╔═══════════════════════════════════════╗
    ║        TEST SERWERA API                ║
    ╚═══════════════════════════════════════╝
    
    🔍 Testuję: {base_url}
    """)
    
    tests_passed = 0
    tests_failed = 0
    
    # Test 1: Strona główna
    print("1️⃣ Test strony głównej...")
    try:
        r = requests.get(base_url, timeout=5)
        if r.status_code == 200:
            print("   ✅ Strona główna działa")
            tests_passed += 1
        else:
            print(f"   ❌ Błąd: status {r.status_code}")
            tests_failed += 1
    except Exception as e:
        print(f"   ❌ Błąd połączenia: {e}")
        tests_failed += 1
    
    # Test 2: Wyszukiwanie
    print("\n2️⃣ Test wyszukiwania (q=miłość)...")
    try:
        r = requests.get(f"{base_url}/api/search?q=miłość", timeout=5)
        data = r.json()
        if data.get('results'):
            print(f"   ✅ Znaleziono {data['count']} wyników")
            tests_passed += 1
        else:
            print("   ⚠️ Brak wyników (może pusta baza?)")
            tests_failed += 1
    except Exception as e:
        print(f"   ❌ Błąd: {e}")
        tests_failed += 1
    
    # Test 3: Statystyki
    print("\n3️⃣ Test statystyk...")
    try:
        r = requests.get(f"{base_url}/api/stats", timeout=5)
        data = r.json()
        print(f"   📊 Dokumentów: {data.get('documents', 0)}")
        print(f"   📊 Fragmentów: {data.get('fragments', 0)}")
        print(f"   📊 Słów: {data.get('total_words', 0)}")
        
        if data.get('documents', 0) > 0:
            print("   ✅ Baza zawiera dane")
            tests_passed += 1
        else:
            print("   ⚠️ Baza wydaje się pusta")
            tests_failed += 1
    except Exception as e:
        print(f"   ❌ Błąd: {e}")
        tests_failed += 1
    
    # Test 4: Wersety
    print("\n4️⃣ Test wyszukiwania wersetów (Mt 5,1)...")
    try:
        r = requests.get(f"{base_url}/api/verse/Mt/5/1", timeout=5)
        data = r.json()
        if data.get('results'):
            print(f"   ✅ Znaleziono {data['count']} komentarzy")
            tests_passed += 1
        else:
            print("   ⚠️ Brak komentarzy do Mt 5,1")
            tests_failed += 1
    except Exception as e:
        print(f"   ❌ Błąd: {e}")
        tests_failed += 1
    
    # Test 5: Data liturgiczna
    print("\n5️⃣ Test dat liturgicznych (Niedziela)...")
    try:
        r = requests.get(f"{base_url}/api/date/Niedziela", timeout=5)
        data = r.json()
        if data.get('results'):
            print(f"   ✅ Znaleziono {data['count']} tekstów")
            tests_passed += 1
        else:
            print("   ⚠️ Brak tekstów na Niedzielę")
            tests_failed += 1
    except Exception as e:
        print(f"   ❌ Błąd: {e}")
        tests_failed += 1
    
    # Podsumowanie
    print("\n" + "="*40)
    print("📊 WYNIKI TESTÓW:")
    print(f"   ✅ Zaliczone: {tests_passed}/5")
    print(f"   ❌ Błędy: {tests_failed}/5")
    print("="*40)
    
    if tests_passed == 5:
        print("\n🎉 WSZYSTKO DZIAŁA IDEALNIE!")
        print("Możesz wdrożyć serwer na zewnętrzny hosting.")
    elif tests_passed >= 3:
        print("\n⚠️ Serwer działa, ale są problemy.")
        print("Sprawdź czy baza jest zaindeksowana.")
    else:
        print("\n❌ Serwer nie działa poprawnie!")
        print("Sprawdź czy:")
        print("1. Serwer jest uruchomiony")
        print("2. Baza biblical_index.db istnieje")
        print("3. Porty nie są zablokowane")
    
    return tests_passed == 5

def main():
    """Główna funkcja"""
    if len(sys.argv) > 1:
        # Test zewnętrznego serwera
        url = sys.argv[1]
        if not url.startswith('http'):
            url = 'https://' + url
        test_api(url)
    else:
        # Test lokalny
        print("💡 Użycie:")
        print("   Lokalny test: python3 test_api.py")
        print("   Zewnętrzny:   python3 test_api.py biblical-api.onrender.com")
        print("")
        test_api()

if __name__ == "__main__":
    main()
