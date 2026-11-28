# Tibia Companion Data

Repozytorium jest backendem danych dla aplikacji Flutter. Workflow pobierają i normalizują dane ze źródeł publicznych, walidują ich strukturę i publikują statyczne pliki JSON przez GitHub Pages. Flutter pobiera dane wyłącznie z `https://codejupi.github.io/tibia-companion-data/api/v1/`.

## Struktura

- `.github/workflows/` – automatyzacja pobierania i wdrażania API.
- `scripts/common/` – współdzielone narzędzia: HTTP, cache plikowy, JSON, logowanie oraz metadane.
- `scripts/<moduł>/` – pobieranie i parsowanie danych konkretnego modułu.
- `docs/api/v1/` – opublikowane pliki API w wersji 1.
- `cache/` – lokalne dane pomocnicze; nie są częścią API.
- `logs/` – rotowane logi lokalne.
- `tests/` – testy jednostkowe i kontraktowe.

Wspólna logika należy do `scripts/common`; logika źródła danych pozostaje w pakiecie modułu. Pliki JSON są publicznym kontraktem API. Zmiany schematu powinny być kompatybilne wstecz lub otrzymać nową wersję API.

## Endpointy API v1

- `https://codejupi.github.io/tibia-companion-data/api/v1/metadata.json`
- `https://codejupi.github.io/tibia-companion-data/api/v1/news.json`
- `https://codejupi.github.io/tibia-companion-data/api/v1/boosted.json`
- `https://codejupi.github.io/tibia-companion-data/api/v1/worlds.json`
- `https://codejupi.github.io/tibia-companion-data/api/v1/events.json`

`metadata.json` zawiera `api_version`, `generated_at` i znaczniki czasu modułów. Pusty timestamp oznacza, że dany moduł nie publikuje jeszcze danych.

## Wymagania i lokalne uruchomienie

Wymagany Python 3.13. Zainstaluj zależności i uruchom moduł:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/news/update.py
pytest
```

Aktualizator News korzysta wyłącznie z TibiaData v5: pobiera listę ostatnich newsów, a szczegóły wyłącznie dla nowych identyfikatorów. `scripts/news/tibiadata_adapter.py` izoluje API TibiaData i mapuje odpowiedzi do domenowego modelu `NewsItem`. Lokalny cache treści znajduje się w `cache/news_items.json`; publikowany `news.json` jest również używany do odtworzenia danych, gdy cache Actions wygasł. Przy błędzie API, timeout albo niepoprawnej odpowiedzi pliki JSON i timestamp News pozostają bez zmian.

## GitHub Actions i GitHub Pages

Workflow `Update data` uruchamia się raz na godzinę lub ręcznie przez `workflow_dispatch`. Konfiguruje Python 3.13, cache pip i cache artykułów, instaluje zależności z `requirements.txt`, uruchamia aktualizator, a następnie commit-uje zmienione dane komunikatem `Update data`. Kolejny etap wdraża katalog `docs/` na GitHub Pages.

W ustawieniach repozytorium włącz GitHub Pages ze źródłem **GitHub Actions**. Workflow wymaga uprawnień `contents: write`, `pages: write` i `id-token: write`. Po udostępnieniu Pages API jest dostępne pod powyższymi adresami.

## Dodawanie modułów

1. Dodaj pakiet `scripts/<nazwa>/` z `__init__.py` i modułem aktualizacji.
2. Umieść wyłącznie logikę właściwą dla źródła w pakiecie modułu; użyj `scripts/common` do zapisu, cache, logów i metadanych.
3. Dodaj kontraktowy JSON do `docs/api/v1/` i zaktualizuj timestamp modułu przez `update_metadata`.
4. Dodaj testy parsera i generatora oraz workflow, jeśli moduł ma aktualizować się automatycznie.

Przygotowane pakiety obejmują `news`, `boosted`, `worlds`, `events`, `hunt`, `bosses`, `houses` i `bazaar`. Dalsze moduły, np. Questy i Char Bazaar, mogą użyć tego samego wzorca.
