# Historia zmian

## 0.1.0 (MVP)

- Pierwsze wydanie dodatku **Polski Głos (Wyoming TTS/STT)** w architekturze 2-w-1.
- W pełni działający lokalny silnik **TTS** oparty o polski model **Wilga** (`lion-ai/wilga`, ONNX Runtime, 24 kHz, CPU).
- Obsługa 7 głosów polskich (`dorota`, `marta`, `zosia`, `nela`, `tomasz`, `kuba`, `jerzy`) oraz 3 angielskich (`emma`, `james`, `henry`).
- Konfigurowalne parametry syntezy: `tts_speed`, `tts_pitch_shift`, `tts_pitch_range`, `tts_sentence_gap`.
- Obsługa klasycznego `Synthesize` oraz strumieniowego TTS (`SynthesizeStart` / `SynthesizeChunk` / `SynthesizeStop` / `SynthesizeStopped`) dla Home Assistant Assist + LLM.
- Trwałe buforowanie wag modelu w `/data/cache` (wykluczone z kopii zapasowych przez `backup_exclude`).
- Automatyczne wykrywanie w Home Assistant przez Supervisor Discovery (`wyoming`).
- Przygotowana warstwa architektoniczna pod przyszłe rozpoznawanie mowy **STT** (przełącznik `enable_stt` z bezpieczną obsługą statusu „wkrótce w v0.2”).
