# Tibia Companion Data

Repozytorium jest bezstanowym pipeline'em danych dla aplikacji Flutter. Generatory tworzą pliki JSON, walidatory sprawdzają ich kontrakty, a GitHub Actions publikuje artefakt przez GitHub Pages. Workflow nie zapisuje plików do brancha i nie wykonuje `git commit` ani `git push`.

## Architektura

- `scripts/common/` – wspólne narzędzia HTTP, cache plikowy, atomowy zapis/odczyt JSON, metadane i logowanie.
- `scripts/news/`, `scripts/boosted/`, `scripts/rashid/` – niezależne moduły z `update.py`, walidacją i logiką specyficzną dla danych.
- `scripts/generate.py` – uruchamia wszystkie generatory.
- `scripts/validate.py` – waliduje wszystkie wymagane dokumenty API.
- `scripts/prepare_pages.py` – kopiuje `api/` do tymczasowego artefaktu `site/`, zachowując ścieżkę URL.
- `api/v1/` – wygenerowane dokumenty API v1. Workflow publikuje ich kopię; nie commit-uje wyników.
- `cache/` – cache modułów udostępniany kolejnym uruchomieniom przez GitHub Actions.
- `tests/` – testy jednostkowe, kontraktowe i integracyjne.

Każdy generator udostępnia `update()` i `validate()`, używa wspólnego `FileCache` oraz zapisuje dane dopiero po poprawnym pobraniu i walidacji. Błędny lub pusty dokument powoduje niezerowy kod wyjścia, więc workflow nie wdraża niepoprawnego artefaktu. Format JSON jest kontraktem Fluttera i pozostaje bez zmian.

## Endpointy

Podstawowe endpointy aplikacji:

- `https://codejupi.github.io/tibia-companion-data/api/v1/news.json`
- `https://codejupi.github.io/tibia-companion-data/api/v1/boosted.json`
- `https://codejupi.github.io/tibia-companion-data/api/v1/rashid.json`

Pozostałe pliki API, w tym `metadata.json`, `worlds.json` i `events.json`, również pozostają w `api/v1/` i zachowują dotychczasowe adresy.

`boosted.json` pobiera creature z TibiaData v5 `/creatures`, a bossa z `/boostablebosses`. TibiaData v5 nie udostępnia endpointu Rashid; `rashid.json` wylicza jego lokalizację z tygodniowej rotacji i czasu server save 10:00 w strefie `Europe/Berlin`.

## Uruchomienie lokalne

Wymagany Python 3.13:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/generate.py
python -m pytest
python scripts/validate.py
python scripts/prepare_pages.py
```

Wygenerowane API trafia do `api/v1/`; lokalny artefakt GitHub Pages trafia do ignorowanego katalogu `site/`.

## GitHub Actions i GitHub Pages

Workflow `Update data` uruchamia się co godzinę lub ręcznie. Jego pipeline:

1. Checkout i instalacja zależności.
2. Przywrócenie cache generatorów.
3. Generowanie wszystkich dokumentów.
4. Testy i walidacja kontraktów JSON.
5. Przygotowanie i wdrożenie artefaktu GitHub Pages.

Workflow ma tylko uprawnienia do odczytu zawartości repozytorium oraz wymagane uprawnienia Pages. Nie wykonuje operacji Git zapisujących do brancha. Włącz GitHub Pages ze źródłem **GitHub Actions**.

## Dodawanie endpointu

1. Dodaj `scripts/<moduł>/update.py` z funkcjami `update()` i `validate()`.
2. Użyj `scripts/common/` do cache, HTTP, JSON, logowania i metadanych.
3. Zapisuj dokument w `api/v1/<endpoint>.json`, zachowując kontrakt API.
4. Dodaj walidację i testy modułu; uwzględnij go w `scripts/generate.py` i `scripts/validate.py`.
5. Dodaj jego timestamp do metadanych i, jeśli potrzebuje osobnego cache, uwzględnij cache w workflow.
6. Dodaj test integracyjny potwierdzający obecność i poprawność nowego dokumentu.

Po walidacji `prepare_pages.py` umieszcza cały katalog `api/` pod katalogiem artefaktu, więc ścieżka publiczna pozostaje `/api/v1/...`.
