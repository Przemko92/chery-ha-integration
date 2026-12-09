# Changelog

## 0.7.0b5

Poprawka nazw po wydaniu 0.7.0. Przy starcie integracja wybiera tabelę identyfikatorów według języka Home Assistanta. Polski zostaje przy polskich `entity_id`. Angielski dostaje angielskie nazwy i angielskie `entity_id`. Inny język (na przykład węgierski) nie jest przepisywany.

### Polski

Widoczne polskie nazwy i polskie `entity_id` są takie jak w 0.7.0. Tabela poniżej dalej obowiązuje, gdy język Home Assistanta to polski.

Angielskie nazwy nie są już kalką polskiego szyku. `Online` nie zmienia się w `pojazd_online`, a czas pracy klimatyzacji po angielsku zostaje `climate_runtime`.

### English

Display names are ordinary English. They no longer follow the Polish word order (`Range total`, `Vehicle find`, `Updates automatic`, `Door front left`).

On the first start, an English Home Assistant renames entity ids to the slug of the English name. It does not write Polish slugs. If 0.7.0 already renamed an English entity to `pojazd_online` or `klimatyzacja_czas_pracy`, this build puts the English id back.

The entity stays. Automations, scripts, dashboards and templates that stored the old `entity_id` have to be updated. Home Assistant does not rewrite those references.

Seat heating and ventilation are selects, not switches, same as in 0.7.0. In English the platform changes and the slug stays: `switch.*_driver_seat_heating` is removed and `select.*_driver_seat_heating` is created.

| Old English `entity_id` | New English `entity_id` |
| --- | --- |
| `sensor.*_range` | `sensor.*_total_range` |
| `sensor.*_range_total` | `sensor.*_total_range` |
| `sensor.*_odometer` | `sensor.*_total_odometer` |
| `sensor.*_odometer_total` | `sensor.*_total_odometer` |
| `sensor.*_range_electric` | `sensor.*_electric_range` |
| `sensor.*_odometer_electric` | `sensor.*_electric_odometer` |
| `sensor.*_range_fuel` | `sensor.*_fuel_range` |
| `sensor.*_fuel_remaining` | `sensor.*_fuel_level` |
| `sensor.*_power_consumption` | `sensor.*_energy_consumption` |
| `sensor.*_climate_minimum_temperature` | `sensor.*_minimum_climate_temperature` |
| `sensor.*_climate_min_temperature` | `sensor.*_minimum_climate_temperature` |
| `sensor.*_climate_maximum_temperature` | `sensor.*_maximum_climate_temperature` |
| `sensor.*_climate_max_temperature` | `sensor.*_maximum_climate_temperature` |
| `sensor.*_last_data_update` | `sensor.*_last_update` |
| `sensor.*_diagnostics_last_update` | `sensor.*_last_update` |
| `sensor.*_diagnostics_command_result` | `sensor.*_command_result` |
| `sensor.*_diagnostics_command_error_code` | `sensor.*_command_error_code` |
| `sensor.*_diagnostics_command_error` | `sensor.*_command_error` |
| `sensor.*_diagnostics_wake_result` | `sensor.*_wake_result` |
| `sensor.*_position_probe_result` | `sensor.*_position_result` |
| `sensor.*_diagnostics_position_result` | `sensor.*_position_result` |
| `sensor.*_departure_next` | `sensor.*_next_departure` |
| `sensor.*_diagnostics_mqtt_reply` | `sensor.*_mqtt_reply` |
| `binary_sensor.*_vehicle_online` | `binary_sensor.*_online` |
| `binary_sensor.*_pojazd_online` | `binary_sensor.*_online` |
| `binary_sensor.*_charging_active` | `binary_sensor.*_charging` |
| `binary_sensor.*_charging_plan` | `binary_sensor.*_scheduled_charging` |
| `binary_sensor.*_charging_fast_charger` | `binary_sensor.*_fast_charger_connected` |
| `binary_sensor.*_vehicle_engine` | `binary_sensor.*_engine` |
| `binary_sensor.*_battery_high_voltage` | `binary_sensor.*_high_voltage_system` |
| `binary_sensor.*_climate_air_purification` | `binary_sensor.*_air_purification` |
| `binary_sensor.*_door_front_left` | `binary_sensor.*_front_left_door` |
| `binary_sensor.*_door_front_right` | `binary_sensor.*_front_right_door` |
| `binary_sensor.*_door_rear_left` | `binary_sensor.*_rear_left_door` |
| `binary_sensor.*_door_rear_right` | `binary_sensor.*_rear_right_door` |
| `binary_sensor.*_window_front_left` | `binary_sensor.*_front_left_window` |
| `binary_sensor.*_window_front_right` | `binary_sensor.*_front_right_window` |
| `binary_sensor.*_window_rear_left` | `binary_sensor.*_rear_left_window` |
| `binary_sensor.*_window_rear_right` | `binary_sensor.*_rear_right_window` |
| `switch.*_window_front_defrost` | `switch.*_front_windshield_defrost` |
| `switch.*_climate_air_purification` | `switch.*_air_purification` |
| `switch.*_charging` | `switch.*_start_charging` |
| `switch.*_charging_start` | `switch.*_start_charging` |
| `switch.*_charging_plan` | `switch.*_scheduled_charging` |
| `switch.*_updates_automatic` | `switch.*_automatic_updates` |
| `switch.*_theft_alarm` | `switch.*_anti_theft_alarm` |
| `switch.*_alarms_anti_theft` | `switch.*_anti_theft_alarm` |
| `switch.*_departure_plan_monday` | `switch.*_monday_departure_plan` |
| `switch.*_departure_plan_tuesday` | `switch.*_tuesday_departure_plan` |
| `switch.*_departure_plan_wednesday` | `switch.*_wednesday_departure_plan` |
| `switch.*_departure_plan_thursday` | `switch.*_thursday_departure_plan` |
| `switch.*_departure_plan_friday` | `switch.*_friday_departure_plan` |
| `switch.*_departure_plan_saturday` | `switch.*_saturday_departure_plan` |
| `switch.*_departure_plan_sunday` | `switch.*_sunday_departure_plan` |
| `lock.*_doors` | `lock.*_door_lock` |
| `lock.*_doors_lock` | `lock.*_door_lock` |
| `select.*_windows_all` | `select.*_windows` |
| `select.*_sunroof_position` | `select.*_sunroof` |
| `select.*_klimatyzacja_czas_pracy` | `select.*_climate_runtime` |
| `button.*_position_locate` | `button.*_locate` |
| `button.*_find_car` | `button.*_find_vehicle` |
| `button.*_vehicle_find` | `button.*_find_vehicle` |
| `button.*_vehicle_wake` | `button.*_wake_vehicle` |
| `button.*_position_refresh` | `button.*_refresh_position` |
| `button.*_diagnostics_refresh_status` | `button.*_refresh_full_status` |
| `button.*_message_read` | `button.*_mark_messages_read` |

The device-name prefix is unchanged. Only the ending moves, for example `sensor.tiggo_range_total` → `sensor.tiggo_total_range`.

## 0.7.0

### Important — entity names changed

On the first start, entity ids that still use the old Polish name are renamed when Home Assistant is in Polish. The entity stays, but automations, scripts, dashboards and templates that stored the old `entity_id` stop working until they use the new one. Home Assistant does not rewrite those references. 0.7.0b5 is the build that keeps English ids in English.

Seat heating and ventilation are no longer switches. The old `switch` entities are removed and replaced by `select` entities (off / low / medium / high). They are not renamed in place.

### Ważne — zmiana nazw encji

Przy pierwszym uruchomieniu 0.7.0 integracja **zmienia identyfikatory encji** (`entity_id`), które nadal mają starą polską nazwę. Encja zostaje ta sama, ale automatyzacje, skrypty, pulpity, szablony i wszystko inne, co trzyma stary `entity_id`, przestaje działać, dopóki nie wskaże nowego identyfikatora. Home Assistant sam tych odwołań nie przepisuje.

Dotyczy instalacji po polsku. Od 0.7.0b5 angielski Home Assistant dostaje angielskie nazwy i angielskie `entity_id`, opisane wyżej. Polskie nazwy dalej są pogrupowane rodzinami (bateria, ładowanie, klimatyzacja, pojazd, diagnostyka, koła).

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
