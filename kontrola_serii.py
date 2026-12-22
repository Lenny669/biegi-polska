#!/usr/bin/env python3
"""Kontrola składów serii i koron: races.json kontra series.json.

series.json, pola serii:
  lata    - lata, na które skład potwierdza źródło (null = jeszcze niepotwierdzone)
  biegi   - oficjalna lista biegów; id = wpisy w races.json (null = cykl bez zamkniętej listy)
  zrodlo  - regulamin lub strona organizatora
  checked - kiedy ostatnio potwierdzono skład u źródła
  proba   - kiedy ostatnio próbowano (także bez skutku)
  poszukiwania - tematy szukania NOWYCH serii (ostatnio = data, wynik = co znaleziono)
  kandydaci    - znalezione serie czekające na potwierdzenie składu
Opcja --szukania N: wymaga N tematów przeszukanych dzisiaj.
Kod wyjścia 1, gdy są BŁĘDY. DO_SPRAWDZENIA = kolejka serii do weryfikacji.
"""
import datetime, json, sys, zoneinfo

def dni(d, dzis):
    return 9999 if not d else (dzis - datetime.date.fromisoformat(d)).days

def szukania(poszukiwania, dzis, wymagane):
    """Ile tematów przeszukano dziś, błędy i kolejka (najdawniej szukane najpierw)."""
    dzisiaj = [p for p in poszukiwania if p['ostatnio'] == dzis.isoformat()]
    bledy = [f'temat „{p["temat"]}”: brak opisu w polu wynik' for p in dzisiaj if not p['wynik'].strip()]
    if len(dzisiaj) < wymagane:
        bledy.append(f'przeszukano dziś {len(dzisiaj)} z {wymagane} wymaganych tematów nowych serii')
    reszta = sorted((p for p in poszukiwania if p not in dzisiaj), key=lambda p: p['ostatnio'] or '')
    return len(dzisiaj), bledy, [p['temat'] for p in reszta]

def kontrola(races, serie, dzis):
    bledy, uwagi, kolejka = [], [], []
    rej = {s['nazwa']: s for s in serie}
    przyszle = [r for r in races if (r.get('end') or r['date']) >= dzis.isoformat()]
    for r in przyszle:
        for n in r.get('series') or []:
            s = rej.get(n)
            if not s:
                bledy.append(f'{r["id"]}: serii „{n}” nie ma w series.json')
                continue
            rok = int(r['date'][:4])
            if s['lata'] is not None and rok not in s['lata']:
                bledy.append(f'{r["id"]}: skład „{n}” nie jest potwierdzony na {rok}')
            if s['biegi'] is not None and not any(r['id'] in b['id'] for b in s['biegi']):
                bledy.append(f'{r["id"]}: nie ma go na liście „{n}”')
    for s in serie:
        n = s['nazwa']
        for b in s['biegi'] or []:
            wpisy = [r for r in przyszle if r['id'] in b['id']]
            for r in wpisy:
                if int(r['date'][:4]) in (s['lata'] or []) and n not in (r.get('series') or []):
                    bledy.append(f'{r["id"]}: brakuje oznaczenia „{n}”')
            if not wpisy:
                uwagi.append(f'BRAK W BAZIE: {b["nazwa"]} ({n})')
        # od listopada i do końca roku ogłaszane są składy na kolejny sezon
        nast = dzis.year + (dzis.month >= 11)
        co = s['co_ile_dni']
        if s['typ'] == 'korona' and s['lata'] is not None and nast not in s['lata']:
            co = min(co, 7)
        zaleglosc = dni(s['checked'], dzis) - co
        if zaleglosc >= 0 and dni(s['proba'], dzis) >= 5:
            kolejka.append((s['typ'] != 'korona', -zaleglosc, n))
    return bledy, uwagi, [n for _, _, n in sorted(kolejka)]

if __name__ == '__main__':
    dzis = datetime.datetime.now(zoneinfo.ZoneInfo('Europe/Warsaw')).date()
    races = json.load(open('races.json', encoding='utf-8'))['races']
    rejestr = json.load(open('series.json', encoding='utf-8'))
    serie = rejestr['serie']
    wymagane = int(sys.argv[sys.argv.index('--szukania') + 1]) if '--szukania' in sys.argv else 0
    bledy, uwagi, kolejka = kontrola(races, serie, dzis)
    ile, bledy_szukania, tematy = szukania(rejestr['poszukiwania'], dzis, wymagane)
    bledy += bledy_szukania
    for b in bledy: print('BŁĄD', b)
    for u in uwagi: print('UWAGA', u)
    print('SERIE_PROBOWANE_DZIS', sum(s['proba'] == dzis.isoformat() for s in serie))
    print('DO_SPRAWDZENIA', len(kolejka), kolejka)
    print('SZUKANIA_DZIS', ile)
    print('TEMATY_DO_SZUKANIA', tematy[:8])
    print('KANDYDACI', [k['nazwa'] for k in rejestr['kandydaci']])
    print('BLEDY_SERII', len(bledy))
    sys.exit(bool(bledy))
