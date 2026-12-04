# Polski Głos (Wyoming TTS/STT)

[![Wersja](https://img.shields.io/badge/wersja-0.1.0--MVP-blue)](polski_glos/CHANGELOG.md)
[![Architektura](https://img.shields.io/badge/architektura-amd64%20%7C%20aarch64-informational)](polski_glos/config.yaml)
[![Protokół](https://img.shields.io/badge/Home%20Assistant-Wyoming%20Protocol-41BDF5)](https://www.home-assistant.io/integrations/wyoming/)
[![Licencja modelu](https://img.shields.io/badge/licencja-CC%20BY--NC%204.0-orange)](https://huggingface.co/lion-ai/wilga)

Lokalny dodatek (Add-on) **2-w-1** dla **Home Assistanta** uruchamiający serwer protokołu **Wyoming** z myślą o polskich użytkownikach:

- **TTS (wersja MVP `0.1.0`):** W pełni działająca lokalna synteza mowy oparta na polskim modelu **Wilga** (ONNX Runtime, 24 kHz mono, CPU — bez PyTorch i eSpeak), ze wsparciem strumieniowego TTS dla **Assist + LLM**.
- **STT (planowane w `0.2.0`):** Przygotowana modułowa architektura oraz przełącznik w UI z bezpieczną obsługą statusu „wkrótce”.

---

## Instalacja w Home Assistant

[![Dodaj repozytorium do Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fborewik%2Fha-polski-glos)

1. Kliknij powyższy przycisk **Dodaj repozytorium do Home Assistant** lub dodaj ręcznie w **Ustawienia → Dodatki → Sklep z dodatkami → ⋮ → Repozytoria** adres:
   ```text
   https://github.com/borewik/ha-polski-glos
   ```
2. Zainstaluj dodatek **Polski Głos (Wyoming TTS/STT)** i uruchom go w zakładce **Informacje**.
3. Home Assistant automatycznie wykryje usługę przez **Supervisor Discovery** — przejdź do **Ustawienia → Urządzenia oraz usługi**, kliknij **Konfiguruj** przy wykrytym serwerze **Wyoming (`wilga`)**, aby dodać encję `tts.wilga`.
4. W **Ustawienia → Asystenci głosowi (Assist)** możesz od razu wybrać `Wilga` jako silnik **Zamiana tekstu na mowę**.

---

## Główne funkcje (`v0.1.0`)

- **Naturalna polska wymowa:** automatyczna normalizacja liczb, dat, jednostek i skrótów (z odmianą przez przypadki i rodzaje w modelu Wilga).
- **Obsługa strumieniowego TTS:** pełna kompatybilność z `SynthesizeStart` / `SynthesizeChunk` / `SynthesizeStop` (szybka odpowiedź głosowa przy współpracy z LLM w Assist) oraz klasycznym `Synthesize`.
- **Niskie opóźnienia:** wstępne pobieranie i rozgrzanie modelu przy starcie dodatku.
- **Czyste kopie zapasowe:** wagi modelu zapisywane są w `/data/cache` i wykluczone z backupów Home Assistant (`backup_exclude: ["cache/*"]`).
- **Obrazy na Debianie (`glibc`):** pełna kompatybilność `onnxruntime` dla `amd64` (x86_64) i `aarch64` (np. Raspberry Pi 4/5).

## Dostępne głosy

| Język | Głosy żeńskie | Głosy męskie | Domyślny |
| --- | --- | --- | --- |
| Polski (`pl`) | `dorota`, `marta`, `zosia`, `nela` | `tomasz`, `kuba`, `jerzy` | `dorota` |
| Angielski (`en`) | `emma` | `james`, `henry` | `emma` |

## Opcje konfiguracyjne

| Opcja | Domyślnie | Zakres / wartości | Opis |
| --- | --- | --- | --- |
| `enable_tts` | `true` | `true` / `false` | Włącza silnik syntezy mowy Wilga (TTS). |
| `tts_voice` | `dorota` | lista głosów | Domyślny głos, gdy wywołanie z HA nie wskaże innego. |
| `tts_language` | `pl` | `pl`, `en` | Model językowy ładowany przy starcie dodatku. |
| `tts_speed` | `1.0` | `0.5` – `2.0` | Mnożnik prędkości mowy. |
| `tts_pitch_shift` | `0.0` | `-1.0` – `1.0` | Przesunięcie tonu w skali log F0 (`0.058` ≈ 1 półton). |
| `tts_pitch_range` | `1.0` | `0.2` – `2.0` | Skala zakresu intonacji. |
| `tts_sentence_gap` | `0.0` | `0.0` – `2.0` | Pauza w sekundach pomiędzy zdaniami. |
| `enable_stt` | `false` | `true` / `false` | Rozpoznawanie mowy STT (*w przygotowaniu – wersja 0.2*). |
| `debug_logging` | `false` | `true` / `false` | Szczegółowe logi diagnostyczne serwera Wyoming. |

---

## Mapa drogowa

- [x] **`v0.1.0` (MVP):** serwer Wyoming TTS oparty na modelu Wilga (ONNX), strumieniowanie dla Assist + LLM, Supervisor Discovery, CI multi-arch (`amd64` / `aarch64`).
- [ ] **`v0.2.0`:** lokalne polskie rozpoznawanie mowy **STT** (np. `sherpa-onnx` / Parakeet) działające równolegle w tym samym dodatku.

---

## Testy lokalne (bez Dockera)

```bash
cd polski_glos
python3 -m venv .venv
source .venv/bin/activate
pip install "wilga>=0.3.0,<0.4.0" "wyoming>=1.8.0,<2.0.0"
python3 tests/test_wyoming_client.py --spawn
```

---

## Licencja i atrybucja

Silnik TTS korzysta z polskiego modelu i biblioteki **Wilga** autorstwa **thelion.ai**:

- Repozytorium modelu: <https://huggingface.co/lion-ai/wilga>
- Licencja modelu i pakietu `wilga`: **CC BY-NC 4.0** — wyłącznie do użytku **niekomercyjnego**, z zachowaniem uznania autorstwa dla **thelion.ai**.
