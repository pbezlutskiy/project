# Реальный сентимент-анализ для Tinkoff API

## Что в проекте
- `balanced_real_sentiment.py` — комплексный анализ: новости (NewsAPI + симуляция Telegram) + рыночные данные из Tinkoff API.
- `sentiment_real_data.py` — упрощённый анализ только по рыночным данным (цена и объёмы) из Tinkoff API.
- `requirements.txt` — зависимости.

## Быстрый старт
1) Установите зависимости:
```bash
pip install -r requirements.txt
```

2) Настройте переменные окружения (через `.env` или прямо в окружении):
- `TINKOFF_SANDBOX_TOKEN` — обязательный, токен для Tinkoff Sandbox.
- `NEWSAPI_KEY` — опциональный, для новостей в `balanced_real_sentiment.py`.

Пример `.env`:
```env
TINKOFF_SANDBOX_TOKEN=your_sandbox_token
NEWSAPI_KEY=optional_newsapi_key
```

## Запуск
- Комплексный анализ (новости + рынок):
```bash
python balanced_real_sentiment.py
```

- Анализ на реальных рыночных данных (без новостей):
```bash
python sentiment_real_data.py
```

### Пример тикера
- В демонстрационных списках тестовых тикеров используется тикер `YDEX`.

## Настройка весов и периода
Параметры можно задавать через переменные окружения:
- `NEWS_WEIGHT` (по умолчанию 0.4)
- `MARKET_WEIGHT` (по умолчанию 0.6)
- `NEWS_WEIGHT_NO_NEWS` (по умолчанию 0.1)
- `MARKET_WEIGHT_NO_NEWS` (по умолчанию 0.9)
- `DEFAULT_DAYS_BACK` (по умолчанию 5)

Пример:
```bash
set NEWS_WEIGHT=0.3
set MARKET_WEIGHT=0.7
set DEFAULT_DAYS_BACK=7
python balanced_real_sentiment.py
```

## Сохранение результатов
Поддерживаются форматы `jsonl` и `csv` для `balanced_real_sentiment.py`:
- `OUTPUT_FORMAT=jsonl` и `OUTPUT_PATH=results.jsonl`
- или `OUTPUT_FORMAT=csv` и `OUTPUT_PATH=results.csv`

Пример:
```bash
set OUTPUT_FORMAT=jsonl
set OUTPUT_PATH=results.jsonl
python balanced_real_sentiment.py
```

## Дополнительные настройки источников и давности
- `RECENCY_HALFLIFE_HOURS` — half-life для затухания давности (по умолчанию 24)
- `SOURCE_WEIGHTS` — веса источников: JSON или пары через запятую
  - Пример JSON: `{ "NewsAPI": 1.0, "Telegram": 0.7 }`
  - Пример пар: `NewsAPI:1.0,Telegram:0.7`

Пример запуска:
```bash
set RECENCY_HALFLIFE_HOURS=12
set SOURCE_WEIGHTS={"NewsAPI":1.0,"Telegram":0.7}
python balanced_real_sentiment.py
```

## Заметки
- Новости: если `NEWSAPI_KEY` не задан, новости из NewsAPI пропускаются, остаётся симуляция Telegram.
- Данные рынка: используются дневные свечи Tinkoff API; результат включает тренд, сигнал по объёмам и итоговый score.
- Проект очищен от старых модулей и примеров, оставлены только рабочие скрипты и минимальные зависимости.

### Улучшения обработки новостей
- Дедупликация новостей по нормализованному заголовку.
- Очистка текста (ссылки, хэштеги, лишние пробелы) и нормализация регистра.
- Взвешивание по источнику (NewsAPI/Telegram) и давности публикации (recency decay, half-life ~24h).
- Пагинация NewsAPI (до 2 страниц) и аккуратные таймауты.

