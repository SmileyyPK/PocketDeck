# PocketDeck 2.0 RC3

Publiczna wersja testowa z 16 grudnia 2026 r. [Instrukcja pada](Gamepad-PL.md).

## Wybór programu

Na Windowsie x64 otwórz PocketDeck-Windows.exe. Na Macu rozpakuj ZIP dla swojego procesora i uruchom PocketDeck.app. Apple Silicon oznacza układy z serii M. W każdej chwili możesz wrócić do edytora przez ikonę w pasku systemowym. Zatrzymanie serwera jest w ustawieniach.

## Pierwsze połączenie

1. Połącz telefon i komputer z tą samą zaufaną siecią prywatną. Podstawowe sterowanie bez skonfigurowanego certyfikatu korzysta z nieszyfrowanego HTTP.
2. Dla pada, makr, zapamiętywania urządzeń i gładzika otwórz Ustawienia → Ustawienia HTTPS. Wybierz **Skonfiguruj HTTPS automatycznie** i w ciągu 5 minut zeskanuj kod telefonem w tej samej zaufanej sieci Wi-Fi. Przed włączeniem zaufania porównaj cały odcisk SHA-256 z ekranem komputera. Jeśli nie możesz go sprawdzić, nie instaluj certyfikatu. Zaufany urząd może wystawiać certyfikaty również dla innych stron. Na iPhonie zainstaluj profil i włącz zaufanie w Ustawienia → Ogólne → To urządzenie → Ustawienia zaufania certyfikatów. Na Androidzie w zabezpieczeniach wybierz instalację certyfikatu CA. Zamknij PocketDeck całkowicie i uruchom ponownie. Własne pliki możesz wskazać w ustawieniach zaawansowanych.
3. Zeskanuj QR. Zatwierdź telefon na komputerze tylko wtedy, gdy sześciocyfrowe kody są zgodne. Wybierz rolę. Dostęp do gładzika nadajesz osobno.
4. Zacznij od szablonu panelu, dostosuj kafelki w edytorze i wyeksportuj kopię JSON przed większymi zmianami.

## Dodatkowe funkcje

- **Spotify** wymaga własnego Client ID, adresu powrotnego `http://127.0.0.1:8792/callback` zarejestrowanego w aplikacji Spotify i zgody w przeglądarce. Po podłączeniu przez ustawienia PocketDeck sam odświeża dostęp.
- **Downloadly i SeeTheMusic** do sterowania z panelu wymagają wariantów dołączonych do wydania PocketDeck. Uruchom jedną kopię danej aplikacji. Polecenia dodasz przez Akcje komputera → Nowe makro. Następnie przypisz makro do kafelka. Downloadly obsługuje pauzę w trakcie pobierania. W SeeTheMusic wartość `next` przełącza styl plakatu.
- **Jasność** zależy od obsługi ekranu przez system. Na Macu polecenie dotyczy głównego ekranu.
- **Skróty** wymagają uruchomienia odpowiedniej aplikacji z domyślną kombinacją klawiszy. Pozycja przypiętego tekstu w Clipzy zależy od kolejności ostatniego użycia.

[Pełna instrukcja po angielsku](studio.md)
