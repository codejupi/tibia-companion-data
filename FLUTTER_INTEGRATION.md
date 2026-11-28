# Integracja Flutter z API

Bazowy adres API v1:

```text
https://codejupi.github.io/tibia-companion-data/api/v1/
```

Flutter wykonuje żądania HTTP tylko do opublikowanych plików JSON, nigdy do Tibia.com ani innych źródeł danych.

## Wykrywanie aktualizacji

Pobierz `metadata.json` i porównuj `modules.news` z ostatnio zapamiętanym timestampem. Jeśli wartość się zmieniła, pobierz `news.json`. `generated_at` opisuje generację metadanych, a `modules.<nazwa>` czas ostatniej aktualizacji konkretnego modułu.

## Pobieranie newsów

GET `news.json`. Odpowiedź zawiera `updated_at`, `count` oraz `items`. Każdy element ma `id`, `title`, `category`, `date`, `thumbnail`, `url` i `content`. Format odpowiedzi pozostaje stały i jest mapowany z TibiaData po stronie repozytorium. `content` może zawierać HTML zwrócony przez API; przed renderowaniem należy traktować go jako niezaufaną treść.

## Przykład Dart

```dart
final baseUri = Uri.parse(
  'https://codejupi.github.io/tibia-companion-data/api/v1/',
);
final metadataResponse = await http.get(baseUri.resolve('metadata.json'));
final metadata = jsonDecode(metadataResponse.body) as Map<String, dynamic>;
final newsVersion = metadata['modules']['news'] as String;

if (newsVersion != previouslySeenNewsVersion) {
  final response = await http.get(baseUri.resolve('news.json'));
  final news = jsonDecode(response.body) as Map<String, dynamic>;
  // Zapisz newsVersion po poprawnym pobraniu i przetworzeniu odpowiedzi.
}
```
