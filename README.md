# Mapa Pamięci
Prywatny katalog miejsc pochówku: osoby, zdjęcia, daty, współrzędne, opis, sektor/rząd/numer. Kod statycznej aplikacji jest publiczny; użytkownicy nie mają kont ani wspólnej bazy. Dane nie są publikowane w repozytorium i pozostają w IndexedDB na urządzeniu.

## Instalacja
Safari na iPhonie → Udostępnij → Do ekranu początkowego → Otwórz jako aplikację internetową. Otwórz aplikację raz online i sprawdź Ustawienia → Tryb offline → Gotowy. GPS wymaga pozwolenia; kompas wymaga osobnego pozwolenia. W trybie offline podkład jest schematem, nie planem alejek. Prowadzenie pokazuje kierunek i odległość w linii prostej; nie należy przechodzić przez nagrobki. Nawigacja po ścieżkach w Mapach Apple jest oddzielną usługą (online).

## Dane i kopie zapasowe
Eksport JSON w Ustawieniach zawiera wszystkie zdjęcia oraz dane; to prywatny plik, nie umieszczaj go na GitHub. Import nie nadpisuje istniejących rekordów: identyczne pomija, konflikty zachowuje jako osobne. Zapisuj kopię do iCloud Drive. Browser storage może zostać usunięty przez system albo przy odinstalowaniu. Przed zmianą adresu lub urządzenia wyeksportuj kopię i zaimportuj pod nowym adresem.

## Hosting
Pliki www są samodzielne, bez zależności wykonawczych. Hosting HTTPS jest wymagany do GPS i service workera. Opcjonalny podkład online pochodzi z OpenStreetMap (obowiązuje atrybucja i zasady kafelków); kafelki nie są pre-cache'owane. Nie wysyłamy listy grobów ani zdjęć. Włączenie podkładu online powoduje żądania kafelków do OSM; może ujawnić obszar mapy i IP. Otwarcie Map Apple przekazuje współrzędne celu. Kod nie wymaga kluczy API.

## Wyszukiwanie i import (1.1.2)
Zakładka „Szukaj grobu w internecie” otwiera najpierw bezpośrednie ogólnopolskie wyszukiwarki Grobonet i eCmentarze. Grobonet otrzymuje wpisane dane przez publiczny formularz GET; eCmentarze otwiera własny formularz. ZCK Kraków przekazuje imię, nazwisko i wybrany cmentarz do oficjalnego lokalizatora; Batowice rozpoznaje jako Prądnik Czerwony. Google pozostaje dodatkiem. Żadne źródło nie gwarantuje kompletności wyników. Nie pobieramy automatycznie cudzych baz.

Wklej skopiowane informacje o wybranym grobie do lokalnego formularza importu. Parser rozpoznaje typowe etykiety, pełne daty, tabelaryczne wiersze z osobami i zweryfikowane współrzędne z linków. Nie rozpoznaje automatycznie skróconych przekierowań ani środka mapy jako pozycji grobu. Przejrzyj formularz przed zapisem. Zdjęcia dodaje użytkownik. Link do źródła jest opcjonalny i przechowywany lokalnie. Baza IndexedDB oraz format kopii zapasowej pozostają zgodne z 1.0.0.

Import zrzutu ekranu: opcjonalny lokalny OCR (Tesseract.js 7.0.0, model języka polskiego). Przy pierwszym użyciu potrzebne połączenie do pobrania kodu WebAssembly i danych językowych z tego samego hostingu aplikacji. Zrzut nie jest wysyłany do żadnej usługi ani zapisywany jako zdjęcie grobu. Wyniki są propozycją i wymagają zatwierdzenia. Rozpoznawanie kilku kart ZCK pokazuje je oddzielnie. Tymczasowe dane wyszukiwania trzymane są lokalnie do godziny lub zatwierdzenia importu.
