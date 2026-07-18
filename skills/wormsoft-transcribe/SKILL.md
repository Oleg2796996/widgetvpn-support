---
name: wormsoft-transcribe
description: Транскрибация аудио через Wormsoft API (gigaam/whisper-large). Использовать, когда пользователь просит разобрать/расшифровать голосовое сообщение, аудиозапись встречи, mp3/wav/ogg/opus файл. Локальный faster-whisper остаётся как fallback.
---

# Wormsoft Transcribe

Whisper-совместимый транскрибатор от Wormsoft (https://ai.wormsoft.ru).

## ✅ Текущее состояние (09.07.2026)

**Wormsoft API РАБОТАЕТ** через `https://ai.wormsoft.ru/api/v1/audio/transcriptions`.

Подтверждено: voice 60 сек (Telegram MPEG 2.5/8 kHz) → HTTP 201, текст вернулся корректно, язык определён как `russian`. Источник фикса: инструкция Роберта от 09.07.2026 09:14 + собственный тест.

**⚠️ НЕ ПУТАТЬ** (частая ошибка):
- ✅ Рабочий URL: `https://ai.wormsoft.ru/api/v1/audio/transcriptions`
- ❌ `https://api.wormsoft.ru/...` — НЕ резолвится в DNS (CNAME не настроен)
- ❌ `/api/gpt/audio/...` — 401 Unauthorized (Роберт уже наступал 2026-07-08)

**Токен:** лежит в `~/.openclaw/workspace/secrets/wormsoft.env`, поле `WS_KEY` (НЕ `WORMSOFT_API_TOKEN`!).

**Качество:** Gigaam заметно лучше faster-whisper small на русском — распознаёт женский род, имена, юртермины, тех-жаргон. 10:55 аудио ВКС расшифровано за ~30 сек.

## Эндпоинт Wormsoft

```
POST https://ai.wormsoft.ru/api/v1/audio/transcriptions
```

Заголовок: `Authorization: Bearer <WS_KEY>`

Тип: `multipart/form-data`

## Параметры Wormsoft

| Поле | Обязательное | Описание |
|------|--------------|----------|
| `file` | да | аудио (mp3, wav, flac, ogg, opus), до 25 МБ |
| `model` | да | `gigaam` (русский) или `whisper-large` (универсальный) |
| `language` | нет | ISO-639-1, например `ru` (всегда прописывать — иначе Gigaam уходит в транслит/EN) |
| `response_format` | нет | `json`, `text`, `srt`, `vtt`, `verbose_json` (для таймкодов) |

**Модели:**
- `gigaam` — рекомендуется для русской речи.
- `whisper-large` — для любого языка.

**Тарификация:** 10 кредитов за секунду аудио (округление вверх). 10 мин ≈ 6 550 кредитов.

## Получение токена Wormsoft

Токен в `~/.openclaw/workspace/secrets/wormsoft.env` (chmod 600). Поле `WS_KEY`.

Если файл отсутствует:
1. Попросить пользователя получить токен в Telegram-боте https://t.me/wormsoft_ai_bot.
2. Создать файл: `WS_KEY=<ключ>` (chmod 600).
3. Перед каждым запросом — загрузить через `set -a; source ~/.openclaw/workspace/secrets/wormsoft.env; set +a`.

## Конвертация MP3 → WAV 16k mono (через PyAV)

Telegram voice идёт в MPEG 2.5 / 8 kHz. Wormsoft API принимает, но **нормализация в WAV 16k mono** даёт более предсказуемый результат и точные таймкоды. Используем PyAV:

```python
import av

input_path = "voice.mp3"
output_path = "voice_norm.wav"

container = av.open(input_path)
in_stream = container.streams.audio[0]
output = av.open(output_path, mode='w', format='wav')
out_stream = output.add_stream('pcm_s16le', rate=16000)
out_stream.layout = 'mono'
out_stream.format = 's16'
resampler = av.AudioResampler(format='s16', layout='mono', rate=16000)

for frame in container.decode(in_stream):
    for rf in resampler.resample(frame):
        for pkt in out_stream.encode(rf):
            output.mux(pkt)
for rf in resampler.resample(None):
    for pkt in out_stream.encode(rf):
        output.mux(pkt)
for pkt in out_stream.encode(None):
    output.mux(pkt)
output.close()
container.close()
```

## cURL-шаблон Wormsoft

```bash
set -a; source ~/.openclaw/workspace/secrets/wormsoft.env; set +a

curl -sS -X POST "https://ai.wormsoft.ru/api/v1/audio/transcriptions" \
  -H "Authorization: Bearer ${WS_KEY}" \
  -F "file=@/tmp/voice_norm.wav" \
  -F "model=gigaam" \
  -F "language=ru" \
  -F "response_format=verbose_json" \
  -o /tmp/result.json

python3 -c "
import json
d = json.load(open('/tmp/result.json'))
print(f'⏱️  {d[\"duration\"]:.1f} сек | 🌐 {d[\"language\"]}')
print(d['text'])
for s in d.get('segments', []):
    print(f'[{s[\"start\"]:.1f} → {s[\"end\"]:.1f}] {s[\"text\"]}')
"
```

## Fallback: faster-whisper локально

```bash
pip install --break-system-packages faster-whisper av
```

```python
from faster_whisper import WhisperModel

# model: tiny | base | small | medium | large-v3
model = WhisperModel('base', device='cpu', compute_type='int8')
segments, info = model.transcribe('audio.wav', language='ru', beam_size=1)

print(f"Language: {info.language} ({info.language_probability:.2f})")
for seg in segments:
    print(f"[{seg.start:6.1f}->{seg.end:6.1f}] {seg.text}")
```

**Производительность на CPU (HP/WSL):**
- `tiny` (75 MB) — 1-2 сек/мин аудио
- `base` (150 MB) — 5-7 сек/мин аудио
- `small` (500 MB) — 15-20 сек/мин аудио
- `medium` (1.5 GB) — 40-60 сек/мин аудио

## Workflow для агента

1. Получить путь к аудиофайлу (Telegram voice/video, mp3, локальный путь).
2. Определить формат через `file <path>` или PyAV.
3. **Сначала попробовать Wormsoft API** (с конвертацией в WAV 16k mono через PyAV):
   - Загрузить `WS_KEY` из `~/.openclaw/workspace/secrets/wormsoft.env`.
   - Определить язык аудио (по умолчанию `ru`).
   - Выбрать модель: `gigaam` для русского, `whisper-large` для остального.
   - POST → `https://ai.wormsoft.ru/api/v1/audio/transcriptions` (НЕ api.wormsoft.ru).
   - **Если HTTP 401/5xx ИЛИ text=""** → fallback на faster-whisper локально.
4. **Fallback на faster-whisper** (если Wormsoft не сработал):
   - Скачать модель (один раз, ~216 МБ для base, 75 МБ для tiny).
   - Запустить транскрибацию.
5. Получить текст → проанализировать (summary, ключевые тезисы, action items, спикеры) и вернуть пользователю.

## Известные грабли

- **URL:** именно `ai.wormsoft.ru`, не `api.wormsoft.ru` (DNS не настроен).
- **Auth header:** именно `/api/v1/audio/transcriptions`, не `/api/gpt/audio/...` (вернёт 401).
- **Без `language=ru`** Gigaam иногда уходит в транслит или вперемешку с английским.
- **Файл > 25 МБ** — сначала нарезать ffmpeg на куски по ~10 мин:
  `ffmpeg -i in.mp3 -ss 0 -t 600 -c copy chunk_001.mp3`.
- **HTTP 502/503** — повторить через 5-10 сек, у Wormsoft бывают короткие даунтаймы.
- **Поле токена** — `WS_KEY`, а не `WORMSOFT_API_TOKEN`.

## Ограничения

- Макс. размер файла Wormsoft: 25 МБ.
- Локальные модели занимают место: tiny 75 МБ, base 150 МБ, small 500 МБ, medium 1.5 ГБ.
- Качество tiny/base для русского — слабое (Wormsoft Gigaam значительно лучше), рекомендуется Wormsoft primary + faster-whisper только как fallback.

## Сравнение Wormsoft Gigaam vs faster-whisper

| Критерий | faster-whisper small int8 | Gigaam (Wormsoft) |
|-----------------------|---------------------------|--------------------|
| Качество на русском | среднее (путает имена, род) | высокое |
| Скорость (10 мин) | ~2-3 мин локально | ~30 сек по API |
| Таймкоды | да | да (verbose_json) |
| Диаризация спикеров | нет | нет (ручная) |
| Стоимость | 0 (CPU) / GPU-минуты | ~6 500 кредитов/10 мин |
| Офлайн | да | нет (нужен ключ) |

**Рекомендация:** для русского и юрматериалов — Gigaam. Whisper — как фоллбэк, если Wormsoft недоступен или нужно офлайн.
