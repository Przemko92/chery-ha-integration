# Changelog

## 0.7.0

### Important — entity names changed

On the first start, entity ids that still use the old Polish name are renamed. The entity stays, but automations, scripts, dashboards and templates that stored the old `entity_id` stop working until they use the new one. Home Assistant does not rewrite those references. English entity ids stay, except `online` → `pojazd_online` and `climate_runtime` → `klimatyzacja_czas_pracy`. Display names change in both languages.

Seat heating and ventilation are no longer switches. The old `switch` entities are removed and replaced by `select` entities (off / low / medium / high). They are not renamed in place.

### Ważne — zmiana nazw encji

Przy pierwszym uruchomieniu 0.7.0 integracja **zmienia identyfikatory encji** (`entity_id`), które nadal mają starą polską nazwę. Encja zostaje ta sama, ale automatyzacje, skrypty, pulpity, szablony i wszystko inne, co trzyma stary `entity_id`, przestaje działać, dopóki nie wskaże nowego identyfikatora. Home Assistant sam tych odwołań nie przepisuje.

Dotyczy instalacji po polsku. Angielskie `entity_id` zostają, poza `online` → `pojazd_online` i `climate_runtime` → `klimatyzacja_czas_pracy`. Widoczne nazwy zmieniają się w obu językach: encje są pogrupowane rodzinami (bateria, ładowanie, klimatyzacja, pojazd, diagnostyka, koła).

**Ogrzewanie i wentylacja foteli** to już nie przełączniki. Stare encje `switch` są usuwane i w ich miejsce powstają listy `select` (wyłączone / niski / średni / wysoki). Tych encji integracja nie przemianowuje — stary przełącznik znika.

Prefiks urządzenia zostaje. Zmienia się tylko końcówka, na przykład `sensor.tiggo_poziom_baterii` → `sensor.tiggo_bateria_poziom`.

| Stary `entity_id` | Nowy `entity_id` |
| --- | --- |
| `sensor.*_tresc_alarmow` | `sensor.*_alarmy_tresc` |
| `sensor.*_nieprzeczytane_wiadomosci` | `sensor.*_wiadomosci_nieprzeczytane` |
| `sensor.*_cisnienie_przedniej_lewej_opony` | `sensor.*_kolo_przednie_lewe_cisnienie` |
| `sensor.*_cisnienie_przedniej_prawej_opony` | `sensor.*_kolo_przednie_prawe_cisnienie` |
| `sensor.*_cisnienie_tylnej_lewej_opony` | `sensor.*_kolo_tylne_lewe_cisnienie` |
| `sensor.*_cisnienie_tylnej_prawej_opony` | `sensor.*_kolo_tylne_prawe_cisnienie` |
| `sensor.*_temperatura_przedniej_lewej_opony` | `sensor.*_kolo_przednie_lewe_temperatura` |
| `sensor.*_temperatura_przedniej_prawej_opony` | `sensor.*_kolo_przednie_prawe_temperatura` |
| `sensor.*_temperatura_tylnej_lewej_opony` | `sensor.*_kolo_tylne_lewe_temperatura` |
| `sensor.*_temperatura_tylnej_prawej_opony` | `sensor.*_kolo_tylne_prawe_temperatura` |
| `sensor.*_poziom_baterii` | `sensor.*_bateria_poziom` |
| `sensor.*_napiecie_baterii_trakcyjnej` | `sensor.*_bateria_napiecie` |
| `sensor.*_prad_baterii_trakcyjnej` | `sensor.*_bateria_prad` |
| `binary_sensor.*_uklad_wysokiego_napiecia` | `binary_sensor.*_bateria_wysokie_napiecie` |
| `sensor.*_moc_ladowania` | `sensor.*_ladowanie_moc` |
| `sensor.*_pozostaly_czas_ladowania` | `sensor.*_ladowanie_pozostaly_czas` |
| `sensor.*_stan_ladowania` | `sensor.*_ladowanie_stan` |
| `sensor.*_stan_zaplanowanego_ladowania` | `sensor.*_ladowanie_stan_zaplanowany` |
| `binary_sensor.*_ladowanie` | `binary_sensor.*_ladowanie_trwa` |
| `binary_sensor.*_kabel_ladowania_podlaczony` | `binary_sensor.*_ladowanie_kabel_podlaczony` |
| `binary_sensor.*_szybka_ladowarka_podlaczona` | `binary_sensor.*_ladowanie_szybka_ladowarka` |
| `switch.*_ladowanie` | `switch.*_ladowanie_start` |
| `switch.*_zaplanowane_ladowanie` | `switch.*_ladowanie_plan` |
| `switch.*_ladowanie_zaplanowane` | `switch.*_ladowanie_plan` |
| `binary_sensor.*_zaplanowane_ladowanie` | `binary_sensor.*_ladowanie_plan` |
| `binary_sensor.*_ladowanie_zaplanowane` | `binary_sensor.*_ladowanie_plan` |
| `time.*_godzina_rozpoczecia_ladowania` | `time.*_ladowanie_godzina_startu` |
| `number.*_czas_trwania_ladowania` | `number.*_ladowanie_czas_trwania` |
| `sensor.*_nazwa_pojazdu` | `sensor.*_pojazd_nazwa` |
| `sensor.*_model_pojazdu` | `sensor.*_pojazd_model` |
| `sensor.*_kolor_pojazdu` | `sensor.*_pojazd_kolor` |
| `sensor.*_zdjecie_pojazdu` | `sensor.*_pojazd_zdjecie` |
| `binary_sensor.*_online` | `binary_sensor.*_pojazd_online` |
| `binary_sensor.*_silnik` | `binary_sensor.*_pojazd_silnik` |
| `binary_sensor.*_oczyszczanie_powietrza` | `binary_sensor.*_klimatyzacja_oczyszczanie_powietrza` |
| `switch.*_oczyszczanie_powietrza` | `switch.*_klimatyzacja_oczyszczanie_powietrza` |
| `sensor.*_minimalna_temperatura_klimatyzacji` | `sensor.*_klimatyzacja_temperatura_min` |
| `sensor.*_maksymalna_temperatura_klimatyzacji` | `sensor.*_klimatyzacja_temperatura_maks` |
| `switch.*_grzej_wszystko` | `switch.*_klimatyzacja_hi` |
| `switch.*_klimatyzacja_grzej_wszystko` | `switch.*_klimatyzacja_hi` |
| `switch.*_chlodz_wszystko` | `switch.*_klimatyzacja_lo` |
| `switch.*_klimatyzacja_chlodz_wszystko` | `switch.*_klimatyzacja_lo` |
| `select.*_czas_pracy_klimatyzacji` | `select.*_klimatyzacja_czas_pracy` |
| `select.*_climate_runtime` | `select.*_klimatyzacja_czas_pracy` |
| `switch.*_ogrzewanie_przedniej_szyby` | `switch.*_szyba_przednia_ogrzewanie` |
| `switch.*_odmrazanie_przedniej_szyby_nawiew` | `switch.*_szyba_przednia_odmrazanie` |
| `switch.*_szyba_przednia_odmrazanie_nawiew` | `switch.*_szyba_przednia_odmrazanie` |
| `switch.*_ogrzewanie_tylnej_szyby` | `switch.*_szyba_tylna_ogrzewanie` |
| `select.*_szyby` | `select.*_szyby_wszystkie` |
| `select.*_szyberdach` | `select.*_szyberdach_pozycja` |
| `lock.*_drzwi` | `lock.*_drzwi_zamek` |
| `switch.*_ogrzewanie_kierownicy` | `switch.*_kierownica_ogrzewanie` |
| `switch.*_alarm_antykradziezowy` | `switch.*_alarmy_antykradziezowy` |
| `sensor.*_zaplanowane_przygotowanie` | `sensor.*_wyjazd_plany` |
| `sensor.*_nastepny_wyjazd` | `sensor.*_wyjazd_nastepny` |
| `time.*_godzina_wyjazdu` | `time.*_wyjazd_godzina` |
| `switch.*_wyjazd_start` | `switch.*_wyjazd_plan` |
| `button.*_zlokalizuj` | `button.*_pozycja_zlokalizuj` |
| `button.*_odswiez_pozycje` | `button.*_pozycja_odswiez` |
| `button.*_znajdz_auto` | `button.*_pojazd_znajdz` |
| `button.*_wybudz_auto` | `button.*_pojazd_wybudz` |
| `button.*_odswiez_pelny_status` | `button.*_diagnostyka_odswiez_status` |
| `button.*_status_odswiez` | `button.*_diagnostyka_odswiez_status` |
| `button.*_wyjazd_za_15_minut` | `button.*_wyjazd_za_15min` |
| `button.*_wyjazd_za_15_min` | `button.*_wyjazd_za_15min` |
| `sensor.*_pozostale_paliwo` | `sensor.*_paliwo_poziom` |
| `sensor.*_zasieg` | `sensor.*_zasieg_laczny` |
| `sensor.*_zasieg_na_paliwie` | `sensor.*_zasieg_paliwo` |
| `sensor.*_przebieg` | `sensor.*_przebieg_laczny` |
| `sensor.*_przebieg_na_pradzie` | `sensor.*_przebieg_elektryczny` |
| `sensor.*_spalanie` | `sensor.*_paliwo_spalanie` |
| `sensor.*_zuzycie_pradu` | `sensor.*_energia_zuzycie` |
| `sensor.*_predkosc_pojazdu` | `sensor.*_pojazd_predkosc` |
| `sensor.*_predkosc` | `sensor.*_pojazd_predkosc` |
| `sensor.*_ostatnie_pobranie_danych` | `sensor.*_diagnostyka_ostatnie_pobranie` |
| `sensor.*_wynik_komendy` | `sensor.*_diagnostyka_wynik_komendy` |
| `sensor.*_wynik_wybudzenia` | `sensor.*_diagnostyka_wynik_wybudzenia` |
| `sensor.*_wynik_odczytu_pozycji` | `sensor.*_diagnostyka_wynik_pozycji` |

Fotele — stary przełącznik jest usuwany, nowa encja to `select`. Po angielsku zostaje ta sama końcówka nazwy, zmienia się tylko platforma (`switch` → `select`), na przykład `switch.*_driver_seat_heating` → `select.*_driver_seat_heating`. Po polsku zmienia się i platforma, i końcówka:

| Usuwany przełącznik | Nowa lista |
| --- | --- |
| `switch.*_ogrzewanie_fotela_kierowcy` | `select.*_fotel_kierowcy_ogrzewanie` |
| `switch.*_ogrzewanie_fotela_pasazera` | `select.*_fotel_pasazera_ogrzewanie` |
| `switch.*_ogrzewanie_fotela_tylnego_lewego` | `select.*_fotel_tylny_lewy_ogrzewanie` |
| `switch.*_ogrzewanie_fotela_tylnego_prawego` | `select.*_fotel_tylny_prawy_ogrzewanie` |
| `switch.*_wentylacja_fotela_kierowcy` | `select.*_fotel_kierowcy_wentylacja` |
| `switch.*_wentylacja_fotela_pasazera` | `select.*_fotel_pasazera_wentylacja` |
| `switch.*_wentylacja_fotela_tylnego_lewego` | `select.*_fotel_tylny_lewy_wentylacja` |
| `switch.*_wentylacja_fotela_tylnego_prawego` | `select.*_fotel_tylny_prawy_wentylacja` |

### Co jeszcze wchodzi w 0.7.0

Wydanie oficjalne zbiera linię `0.7.0b1`–`0.7.0b4` oraz numer seryjny VIN z 0.6.1.

* **Wiadomości.** Sensor Messages pokazuje najnowszą wiadomość, obok jest liczba nieprzeczytanych. Skrzynka (do 2000 wpisów) jest w `.storage` i w `config/chery_messages.json`.
* **Wyjazd.** Godzina wyjazdu i przełącznik planu na każdy dzień tygodnia. Plany są czytane z `travelQuery`. „Wyjazd za 15 minut” ustawia wyjazd na teraz + 15 minut i przywraca poprzedni plan.
* **Ładowanie.** Koniec okna ładowania, czas trwania od 1 h do 24 h co 15 minut. Sterowanie ładowaniem i wyjazdem wraca z Konfiguracji do Sterowania.
* **Klimatyzacja.** Czas pracy 5, 10 albo 15 minut, zapamiętywany po restarcie Home Assistanta.
* **Diagnostyka.** Kod i opis błędu komendy (`brak`, gdy komenda przeszła). Zajęte auto (`A00082`) jest ponawiane po 6 i 10 sekundach. Ostatnia odpowiedź MQTT nie ginie przy odświeżeniu statusu.
* **Maska.** Sensor maski jest domyślnie wyłączony.
* VIN jest numerem seryjnym urządzenia.

**Full Changelog**: https://github.com/Przemko92/chery-ha-integration/compare/0.6.1...0.7.0
