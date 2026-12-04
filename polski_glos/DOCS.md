# Polski Głos (Wyoming TTS/STT)

Lokalny, lekki dodatek 2-w-1 dla Home Assistanta dostarczający polską syntezę mowy (**TTS**) poprzez protokół **Wyoming**, z architekturą przygotowaną pod przyszłe rozpoznawanie mowy (**STT** w wersji 0.2).

W wersji **0.1.0 (MVP)** dodatek uruchamia silnik **Wilga** (ONNX Runtime, 24 kHz mono, bez PyTorch i bez eSpeak), z obsługą zarówno klasycznego `Synthesize`, jak i strumieniowego TTS dla **Home Assistant Assist + LLM**.

## Dostępne głosy

### Język polski (`tts_language: pl`)
- **Żeńskie:** `dorota` (domyślny), `marta`, `zosia`, `nela`
- **Męskie:** `tomasz`, `kuba`, `jerzy`

### Język angielski (`tts_language: en`)
- **Żeński:** `emma` (domyślny dla `en`)
- **Męskie:** `james`, `henry`

## Konfiguracja opcji

| Opcja | Domyślnie | Opis |
| --- | --- | --- |
| `enable_tts` | `true` | Włącza silnik syntezy mowy Wilga (Wyoming TTS). |
| `tts_voice` | `dorota` | Domyślny głos używany, gdy wywołanie z HA nie wskaże innego głosu. |
| `tts_language` | `pl` | Model językowy ładowany przy starcie (`pl` lub `en`). |
| `tts_speed` | `1.0` | Prędkość mówienia (`0.5` – `2.0`). |
| `tts_pitch_shift` | `0.0` | Przesunięcie tonu w skali log F0 (`-1.0` – `1.0`; `0.058` ≈ 1 półton). |
| `tts_pitch_range` | `1.0` | Zakres intonacji (`0.2` – `2.0`). |
| `tts_sentence_gap` | `0.0` | Pauza w sekundach między zdaniami (`0.0` – `2.0`). |
| `enable_stt` | `false` | Przełącznik przyszłego modułu STT (*w przygotowaniu – wersja 0.2*). |
| `debug_logging` | `false` | Włącza szczegółowe logi debugowania. |

## Integracja z Home Assistant

1. Uruchom dodatek w zakładce **Informacje** i sprawdź w **Logach**, czy model został załadowany.
2. Home Assistant automatycznie wykryje nową usługę **Wyoming Protocol** (poprzez Supervisor Discovery) i wyświetli powiadomienie w **Ustawienia → Urządzenia oraz usługi**.
3. Kliknij **Konfiguruj** przy wykrytym urządzeniu Wyoming — w systemie pojawi się encja `tts.wilga`.
4. Jeśli chcesz używać asystenta głosowego, przejdź do **Ustawienia → Asystenci głosowi (Assist)** i wybierz `Wilga` oraz preferowany głos (np. `dorota` lub `tomasz`) w sekcji **Zamiana tekstu na mowę**.

## Przechowywanie danych i kopie zapasowe

Pobrane wagi modelu (ok. 24 MB dla języka polskiego) są zapisywane wyłącznie w trwałym katalogu `/data/cache` i wykluczone z kopii zapasowych Home Assistanta (`backup_exclude: ["cache/*"]`).

## Licencja i atrybucja modelu

Silnik TTS wykorzystuje projekt **Wilga** stworzony przez **thelion.ai**:
- Repozytorium modelu: <https://huggingface.co/lion-ai/wilga>
- Licencja modelu i pakietu `wilga`: **CC BY-NC 4.0** (wyłącznie do użytku **niekomercyjnego**, z zachowaniem uznania autorstwa dla `thelion.ai`).
