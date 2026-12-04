# Polski Głos (Wyoming TTS/STT) – Dodatek do Home Assistant

Repozytorium dodatku (Add-on) dla Home Assistanta uruchamiającego lokalny serwer protokołu **Wyoming** w architekturze **2-w-1** dla polskich użytkowników:

- **TTS (wersja MVP `0.1.0`):** W pełni działająca lokalna synteza mowy oparta o polski model **Wilga** (ONNX Runtime, 24 kHz, CPU — bez PyTorch i eSpeak), ze wsparciem strumieniowego TTS dla **Assist + LLM**.
- **STT (planowane w `0.2.0`):** Przygotowana modularna warstwa architektoniczna oraz przełącznik w UI z bezpieczną obsługą statusu „wkrótce”.

## Szybkie dodanie repozytorium do Home Assistant

> Przed użyciem przycisku podmień `<TWOJ_NICK_GITHUB>` na swoją nazwę użytkownika lub organizacji GitHub w adresie URL repozytorium.

[![Dodaj repozytorium do Home Assistant](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2F%3CTWOJ_NICK_GITHUB%3E%2Fha-polski-glos)

Alternatywnie w Home Assistant OS:
1. Przejdź do **Ustawienia → Dodatki → Sklep z dodatkami → ⋮ → Repozytoria**.
2. Dodaj adres `https://github.com/<TWOJ_NICK_GITHUB>/ha-polski-glos`.
3. Zainstaluj dodatek **Polski Głos (Wyoming TTS/STT)**.

## Główne funkcje (v0.1.0)

- 7 naturalnych głosów polskich (`dorota`, `marta`, `zosia`, `nela`, `tomasz`, `kuba`, `jerzy`) oraz 3 angielskie (`emma`, `james`, `henry`).
- Konfigurowalne parametry głosu w UI: `tts_speed`, `tts_pitch_shift`, `tts_pitch_range`, `tts_sentence_gap`.
- Obsługa klasycznego `Synthesize` oraz strumieniowego `SynthesizeStart` / `SynthesizeChunk` / `SynthesizeStop`.
- Wstępne pobieranie i rozgrzanie modelu przy starcie do `/data/cache` (wykluczone z kopii zapasowych HA).
- Automatyczne wykrywanie przez **Supervisor Discovery** (`wyoming`).
- Obrazy Docker oparte na Debianie (`amd64` oraz `aarch64`, wymagane przez `onnxruntime`).

## Testy lokalne

```bash
cd polski_glos
python3 -m venv .venv
source .venv/bin/activate
pip install "wilga>=0.3.0,<0.4.0" "wyoming>=1.8.0,<2.0.0"
python3 tests/test_wyoming_client.py --spawn
```

## Licencja i atrybucja

Silnik TTS korzysta z polskiego modelu i biblioteki **Wilga** autorstwa **thelion.ai**:
- Strona modelu: <https://huggingface.co/lion-ai/wilga>
- Licencja: **CC BY-NC 4.0** (wyłącznie do użytku **niekomercyjnego**; wymagane uznanie autorstwa `thelion.ai`).
