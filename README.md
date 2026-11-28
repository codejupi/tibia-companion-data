# Tibia Companion Data

Repozytorium pobiera i przetwarza dane z publicznych źródeł, a następnie publikuje gotowe pliki JSON w `data/`. Aplikacja Flutter korzysta wyłącznie z tych statycznych plików (np. `https://raw.githubusercontent.com/<user>/tibia-companion-data/main/data/news.json`), nigdy bezpośrednio z Tibia.com.

## Architektura

- `.github/workflows/` – automatyzacja aktualizacji i publikacji.
- `scripts/common/` – współdzielone logowanie, HTTP, operacje na plikach, GitHub, narzędzia i cache.
- `scripts/<moduł>/` – niezależne zadania modułów: `news`, `boosted`, `worlds`, `events`, `houses`, `hunt` (oraz przyszłe `bosses`, `char_bazaar` itd.).
- `data/` – publiczne, gotowe do pobrania pliki JSON.
- `logs/` – lokalne logi rotowane; nie są publikowane.
- `tests/` – testy.

Każdy moduł powinien pobierać dane przez `common.http`, przetwarzać je we własnym pakiecie i zapisywać atomowo przez `common.filesystem`. Wspólne zachowanie umieszczaj w `common`, a logikę specyficzną dla źródła w module. Pliki w `data/` są kontraktem API dla klienta Flutter; zmiany ich schematu powinny być świadome i kompatybilne.

## Lokalne uruchomienie

Wymagany jest Python 3.13. Utwórz środowisko i zainstaluj zależności:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m playwright install chromium
python scripts/news/update.py
pytest
```

Aktualizator News na tym etapie nie pobiera ani nie parsuje źródeł. Tworzy jedynie początkowy `data/news.json` w formacie `{"updated_at":"...","items":[]}`.

## GitHub Actions

Workflow `Update News` działa co 30 minut oraz ręcznie przez `workflow_dispatch`. Używa Pythona 3.13, cache pip, instaluje zależności i Chromium Playwright, uruchamia `python scripts/news/update.py`, a następnie tworzy commit `Update News` tylko wtedy, gdy `data/news.json` uległ zmianie. Repozytorium Actions musi mieć uprawnienie `contents: write`.

## Dodawanie modułów

1. Utwórz pakiet `scripts/<nazwa>/` z `__init__.py` oraz skryptem `update.py`.
2. Umieść logikę specyficzną dla modułu w tym pakiecie; współdzielone elementy dodawaj do `scripts/common/`.
3. Zdefiniuj stabilny schemat wyjściowego JSON w `data/` i zapisuj go atomowo.
4. Dodaj testy oraz osobny workflow w `.github/workflows/`, jeśli moduł ma być aktualizowany automatycznie.

Pakiety przygotowane w repozytorium: `news`, `boosted`, `worlds`, `events`, `houses`, `hunt`. Kolejne można dodać według tego samego wzorca.
