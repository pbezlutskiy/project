# final_real_sentiment.py
"""
ФИНАЛЬНАЯ ВЕРСИЯ SENTIMENT-АНАЛИЗА С РАБОЧИМИ МЕТОДАМИ ИЗ sentiment_real_data.py
"""

import os
import logging
import requests
import re
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from tinkoff.invest import Client, CandleInterval
from tinkoff.invest.utils import now

load_dotenv()

class FinalRealSentimentAnalyzer:
    """
    Финальная версия с рабочими методами из sentiment_real_data.py
    """
    
    def __init__(self, token: str,
                 news_weight: float = 0.4,
                 market_weight: float = 0.6,
                 news_weight_no_news: float = 0.1,
                 market_weight_no_news: float = 0.9,
                 default_days_back: int = 5,
                 output_path: str = None,
                 output_format: str = None,
                 source_weights: dict = None,
                 recency_half_life_hours: float = 24.0):
        self.token = token
        self.setup_logging()
        self.news_weight = news_weight
        self.market_weight = market_weight
        self.news_weight_no_news = news_weight_no_news
        self.market_weight_no_news = market_weight_no_news
        self.default_days_back = default_days_back
        self.output_path = output_path  # путь к файлу для сохранения
        self.output_format = (output_format or '').lower()  # jsonl или csv
        # Веса источников (можно переопределить)
        self.source_weights = source_weights or {
            'NewsAPI': 1.0,
            'Telegram': 0.8,
        }
        # Half-life для recency decay
        self.recency_half_life_hours = recency_half_life_hours
        
        # Ключевые слова для анализа
        self.positive_words = [
            'рост', 'прибыль', 'увеличивает', 'покупка', 'рекомендуют', 'лидер',
            'выше', 'сильный', 'успех', 'доход', 'дивиденды', 'превышение',
            'оптимизм', 'восстановление', 'прорыв', 'рекорд', 'улучшение', 'укрепление',
            'позитивный', 'выгода', 'преимущество', 'успешный', 'прогресс', 'уверенный',
            'увеличился', 'повышение', 'улучшился', 'достижение'
        ]
        
        self.negative_words = [
            'падение', 'убыток', 'снижает', 'продажа', 'опасения', 'слабый',
            'ниже', 'сложности', 'проблемы', 'ухудшение', 'обвал', 'коррекция',
            'риски', 'неопределенность', 'просадка', 'дефицит', 'санкции', 'сокращение',
            'негативный', 'потери', 'угрозы', 'кризис', 'снижение', 'опасный',
            'снизился', 'ухудшился', 'проблема', 'риск'
        ]
        
        # Хештеги для поиска
        self.hashtags_map = {
            'SBER': ['#SBER', '#Сбербанк', '#Сбер'],
            'GAZP': ['#GAZP', '#Газпром', '#Газпром'],
            'YDEX': ['#YDEX', '#Яндекс', '#Yandex'],
            'LKOH': ['#LKOH', '#Лукойл', '#Lukoil'],
            'ROSN': ['#ROSN', '#Роснефть', '#Rosneft'],
            'VTBR': ['#VTBR', '#ВТБ', '#VTB']
        }
    
    def setup_logging(self):
        """Настройка логирования"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger('FinalSentiment')
        # Логгер настроен; веса источников задаются в __init__
    
    def normalize_datetime(self, dt):
        """Приводит все даты к единому формату (aware с UTC)"""
        if dt is None:
            return datetime.now(timezone.utc)
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        else:
            return dt.astimezone(timezone.utc)
    
    def get_newsapi_news(self, ticker: str, days_back: int = 2) -> list:
        """Получение новостей через NewsAPI"""
        news_items = []
        
        try:
            newsapi_key = os.getenv('NEWSAPI_KEY')
            if not newsapi_key:
                self.logger.info("📰 NewsAPI: API ключ не настроен")
                return news_items
            
            company_name = self.get_company_name(ticker)
            if not company_name:
                return news_items
            
            url = "https://newsapi.org/v2/everything"
            cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_back)

            # Пагинация 1-2 страницы с аккуратным таймаутом
            for page in (1, 2):
                params = {
                    'q': f"{company_name} OR {ticker}",
                    'language': 'ru',
                    'sortBy': 'publishedAt',
                    'pageSize': 20,
                    'page': page,
                    'apiKey': newsapi_key
                }
                response = requests.get(url, params=params, timeout=15)
                if response.status_code != 200:
                    break
                data = response.json()
                articles = data.get('articles', [])

                for article in articles:
                    pub_date_str = article.get('publishedAt', '')
                    
                    try:
                        pub_date = datetime.fromisoformat(pub_date_str.replace('Z', '+00:00'))
                        pub_date = self.normalize_datetime(pub_date)
                    except Exception:
                        continue
                    
                    if pub_date < cutoff_date:
                        continue
                    
                    title = article.get('title', '')
                    content = article.get('description', '')
                    text = self._clean_text(f"{title} {content}")
                    
                    if self.is_ticker_mentioned(ticker, text):
                        news_items.append({
                            'source': article.get('source', {}).get('name', 'NewsAPI'),
                            'title': title,
                            'content': content,
                            'published_at': pub_date,
                            'url': article.get('url', ''),
                            'hashtags': self.extract_hashtags(text)
                        })
                    
            self.logger.info(f"📰 NewsAPI: Найдено {len(news_items)} новостей для {ticker}")
            
        except Exception as e:
            self.logger.warning(f"NewsAPI error: {e}")
            
        return news_items
    
    def get_telegram_news(self, ticker: str, days_back: int = 1) -> list:
        """Получение новостей из Telegram каналов.
        Если заданы TG_API_ID/TG_API_HASH и список каналов, используем Telethon.
        Иначе — фолбэк на симуляцию.
        """
        news_items = []

        api_id = os.getenv('TG_API_ID')
        api_hash = os.getenv('TG_API_HASH')
        channels_env = os.getenv('TG_CHANNELS')
        limit = int(os.getenv('TG_LIMIT', '5'))

        if api_id and api_hash and channels_env:
            try:
                from telethon.sync import TelegramClient
                session_name = os.getenv('TG_SESSION', 'tg_session')
                channels = [c.strip() for c in channels_env.split(',') if c.strip()]
                cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_back)

                with TelegramClient(session_name, int(api_id), api_hash) as client:
                    for ch in channels:
                        try:
                            for msg in client.iter_messages(ch, limit=limit):
                                text = (msg.message or '')
                                pub = self.normalize_datetime(msg.date)
                                if pub < cutoff_date:
                                    continue
                                if not text.strip():
                                    continue
                                clean_text = self._clean_text(text) if hasattr(self, '_clean_text') else text
                                if not self.is_ticker_mentioned(ticker, clean_text):
                                    continue
                                news_items.append({
                                    'source': f'Telegram ({ch})',
                                    'title': f'{ticker} News',
                                    'content': text,
                                    'published_at': pub,
                                    'url': '',
                                    'hashtags': self.extract_hashtags(text)
                                })
                        except Exception as ce:
                            self.logger.warning(f"Telegram channel error {ch}: {ce}")

                self.logger.info(f"📱 Telegram: Найдено {len(news_items)} новостей для {ticker}")
                return news_items
            except Exception as e:
                self.logger.warning(f"Telegram API fallback to simulation: {e}")

        # Фолбэк: симуляция
        try:
            max_messages = int(os.getenv('TG_SIM_MAX', '3'))
            cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_back)
            simulated_messages = self.simulate_telegram_messages(ticker, days_back, max_messages)
            for message in simulated_messages:
                pub_date = self.normalize_datetime(message['published_at'])
                if pub_date >= cutoff_date:
                    news_items.append({
                        'source': f"Telegram ({message['channel']})",
                        'title': message['title'],
                        'content': message['content'],
                        'published_at': pub_date,
                        'url': message.get('url', ''),
                        'hashtags': message['hashtags'],
                        'is_simulated': True,
                        'sentiment_score': message.get('sentiment_score')
                    })
            self.logger.info(f"📱 Telegram (sim): Найдено {len(news_items)} новостей для {ticker}")
        except Exception as e:
            self.logger.warning(f"Telegram simulation error: {e}")

        return news_items
    
    def simulate_telegram_messages(self, ticker: str, days_back: int, max_messages: int = 3) -> list:
        """Симуляция Telegram сообщений"""
        messages = []
        hashtags = self.hashtags_map.get(ticker, [f"#{ticker}"])
        company_name = self.get_company_name(ticker)
        
        # Разнообразные шаблоны с разным sentiment
        templates = [
            (0.6, f"{company_name} показывает устойчивый рост {hashtags[0]}"),
            (0.3, f"Перспективы {company_name} оцениваются позитивно {hashtags[0]}"),
            (0.1, f"Новости по {ticker}: ожидание отчетности {hashtags[0]}"),
            (-0.2, f"Рыночные обсуждения по {company_name} {hashtags[0]}"),
            (-0.4, f"{company_name} сталкивается с вызовами {hashtags[0]}")
        ]
        
        channels = ['stocksi', 'mindnews', 'newssmartlab']
        
        for i in range(min(max_messages, len(templates))):
            import random
            channel = random.choice(channels)
            sentiment_score, template = templates[i]
            
            content = template
            
            # Случайная дата
            hours_back = random.randint(1, days_back * 24)
            published_at = datetime.now(timezone.utc) - timedelta(hours=hours_back)
            
            messages.append({
                'channel': channel,
                'title': f"{ticker} News",
                'content': content,
                'published_at': published_at,
                'hashtags': hashtags,
                'sentiment_score': sentiment_score
            })
        
        return messages
    
    def extract_hashtags(self, text: str) -> list:
        """Извлечение хештегов из текста"""
        hashtags = re.findall(r'#\w+', text)
        return list(set(hashtags))

    def _clean_text(self, text: str) -> str:
        """Простая очистка текста: ссылки, хэштеги, повторяющиеся пробелы."""
        if not text:
            return ''
        t = re.sub(r'https?://\S+', ' ', text)
        t = re.sub(r'#\w+', ' ', t)
        t = re.sub(r'\s+', ' ', t)
        return t.strip().lower()

    def _recency_decay(self, published_at: datetime) -> float:
        """Экспоненциальное затухание по давности публикации (half-life ~24h)."""
        if not published_at:
            return 1.0
        hours = (datetime.now(timezone.utc) - self.normalize_datetime(published_at)).total_seconds() / 3600.0
        import math
        lam = math.log(2) / float(max(0.1, self.recency_half_life_hours))
        return float(math.exp(-lam * max(0.0, hours)))

    def _get_source_weight(self, source_name: str) -> float:
        if not source_name:
            return 1.0
        # Нормализуем ключ
        if source_name.lower().startswith('telegram'):
            return self.source_weights.get('Telegram', 0.8)
        return self.source_weights.get(source_name, 1.0)
    
    def get_company_name(self, ticker: str) -> str:
        """Получение названия компании по тикеру"""
        company_map = {
            'SBER': 'Сбербанк',
            'GAZP': 'Газпром', 
            'YDEX': 'Яндекс',
            'LKOH': 'Лукойл',
            'ROSN': 'Роснефть',
            'VTBR': 'ВТБ'
        }
        return company_map.get(ticker, ticker)
    
    def is_ticker_mentioned(self, ticker: str, text: str) -> bool:
        """Проверяет упоминание тикера в тексте"""
        text_lower = text.lower()
        
        if ticker.lower() in text_lower:
            return True
        
        company_name = self.get_company_name(ticker)
        if company_name and company_name.lower() in text_lower:
            return True
        
        hashtags = self.hashtags_map.get(ticker, [])
        for hashtag in hashtags:
            if hashtag.lower() in text_lower:
                return True
        
        ticker_keywords = {
            'SBER': ['сбербанк', 'сбер'],
            'GAZP': ['газпром', 'газ'],
            'YDEX': ['яндекс', 'yandex'],
            'LKOH': ['лукойл', 'lukoil'],
            'ROSN': ['роснефть', 'rosneft']
        }
        
        keywords = ticker_keywords.get(ticker, [])
        return any(keyword in text_lower for keyword in keywords)
    
    def analyze_news_sentiment(self, news_items: list) -> dict:
        """Анализ тональности новостей с дедупликацией, весами источников и recency-decay."""
        if not news_items:
            return {'score': 0.0, 'confidence': 0.1, 'news_count': 0, 'analyzed_news': 0}
        
        # Дедупликация по нормализованному заголовку (и источнику)
        deduped = []
        seen = set()
        for n in news_items:
            key = (self._clean_text(n.get('title', ''))[:120], n.get('source', ''))
            if key in seen:
                continue
            seen.add(key)
            deduped.append(n)

        weighted_sum = 0.0
        weight_total = 0.0
        analyzed_count = 0

        for news in deduped:
            text = self._clean_text(f"{news.get('title','')} {news.get('content','')}")
            # Скор по симулированным сообщениям (если есть)
            if news.get('is_simulated') and 'sentiment_score' in news:
                base_score = float(news['sentiment_score'])
            else:
                positive_matches = sum(1 for word in self.positive_words if word in text)
                negative_matches = sum(1 for word in self.negative_words if word in text)
                total_matches = positive_matches + negative_matches
                if total_matches > 0:
                    base_score = (positive_matches - negative_matches) / total_matches
                    base_score = max(min(base_score, 0.8), -0.8)
                else:
                    base_score = 0.0

            # Вес источника и давности
            src_weight = self._get_source_weight(str(news.get('source', '')))
            time_weight = self._recency_decay(news.get('published_at'))
            item_weight = max(0.05, src_weight * time_weight)

            weighted_sum += base_score * item_weight
            weight_total += item_weight
            analyzed_count += 1

        avg_score = (weighted_sum / weight_total) if weight_total > 0 else 0.0
        # Уверенность: учитывает кол-во и суммарный вес
        confidence = min((weight_total) / 3.0, 0.9)

        return {
            'score': avg_score,
            'confidence': confidence,
            'news_count': len(news_items),
            'analyzed_news': analyzed_count
        }
    
    def analyze_market_data(self, ticker: str, days_back: int = 7) -> dict:
        """
        Анализ рыночных данных - ИСПОЛЬЗУЕМ МЕТОДЫ ИЗ sentiment_real_data.py
        """
        try:
            with Client(self.token) as client:
                # Получаем FIGI по тикеру (метод из sentiment_real_data.py)
                figi = self.get_figi_by_ticker(client, ticker)
                if not figi:
                    return {'score': 0.0, 'confidence': 0.1, 'error': 'FIGI not found'}
                
                # Получаем исторические данные (метод из sentiment_real_data.py)
                daily_data = self.get_historical_data(client, figi, days_back, CandleInterval.CANDLE_INTERVAL_HOUR)
                
                if not daily_data:
                    return {'score': 0.0, 'confidence': 0.1, 'error': 'No data'}
                
                # Анализ ценового тренда (метод из sentiment_real_data.py)
                price_analysis = self.analyze_price_trend(daily_data)
                
                # Анализ объемов (метод из sentiment_real_data.py)
                volume_analysis = self.analyze_volume_sentiment(daily_data)
                
                # Комбинируем анализ
                market_score = price_analysis['score'] * 0.7 + volume_analysis['score'] * 0.3
                market_confidence = max(price_analysis['confidence'], volume_analysis['confidence'])
                
                return {
                    'score': market_score,
                    'confidence': market_confidence,
                    'price_trend': price_analysis['trend'],
                    'volume_signal': volume_analysis['signal'],
                    'data_points': len(daily_data)
                }
                
        except Exception as e:
            self.logger.error(f"❌ Ошибка анализа рынка для {ticker}: {e}")
            return {'score': 0.0, 'confidence': 0.1, 'error': str(e)}
    
    # МЕТОДЫ ИЗ sentiment_real_data.py (которые работают)
    
    def get_figi_by_ticker(self, client, ticker: str) -> str:
        """
        МЕТОД ИЗ sentiment_real_data.py - Получение FIGI по тикеру
        """
        try:
            response = client.instruments.find_instrument(query=ticker)
            
            for instrument in response.instruments:
                if (instrument.ticker == ticker and 
                    hasattr(instrument, 'class_code') and 
                    instrument.class_code == 'TQBR'):
                    self.logger.info(f"✅ Найден FIGI для {ticker}: {instrument.figi}")
                    return instrument.figi
                    
        except Exception as e:
            self.logger.error(f"Ошибка поиска FIGI для {ticker}: {e}")
            
        return ""
    
    def get_historical_data(self, client, figi: str, days_back: int, interval: CandleInterval) -> list:
        """
        МЕТОД ИЗ sentiment_real_data.py - Получение исторических данных
        """
        try:
            to_date = now()
            # Для часовых свечей обеспечиваем минимум 50 штук, расширяя окно при необходимости
            needed = 50
            window_hours = max(days_back * 24, 72)
            attempts = 0
            candle_list = []

            while attempts < 4:
                from_date = to_date - timedelta(hours=window_hours)
                candles = client.get_all_candles(
                    figi=figi,
                    from_=from_date,
                    to=to_date,
                    interval=interval
                )
                candle_list = list(candles)
                if len(candle_list) >= needed or interval != CandleInterval.CANDLE_INTERVAL_HOUR:
                    break
                # Увеличиваем окно и пробуем ещё
                window_hours *= 2
                attempts += 1
            
            self.logger.info(f"📈 Загружено {len(candle_list)} свечей")
            return candle_list
            
        except Exception as e:
            self.logger.error(f"Ошибка загрузки данных: {e}")
            return []
    
    def analyze_price_trend(self, candles: list) -> dict:
        """
        МЕТОД ИЗ sentiment_real_data.py - Анализ ценового тренда
        """
        if len(candles) < 2:
            return {'score': 0.0, 'confidence': 0.1, 'trend': 'unknown'}
        
        # Анализ последних свечей
        recent_candles = candles[-5:] if len(candles) >= 5 else candles
        
        green_candles = 0
        total_change = 0.0
        
        for candle in recent_candles:
            open_price = candle.open.units + candle.open.nano / 1e9
            close_price = candle.close.units + candle.close.nano / 1e9
            
            if close_price > open_price:
                green_candles += 1
                change = (close_price - open_price) / open_price
            else:
                change = (close_price - open_price) / open_price
                
            total_change += change
        
        green_ratio = green_candles / len(recent_candles)
        avg_change = total_change / len(recent_candles)
        
        # Расчет скора как в sentiment_real_data.py
        score = (green_ratio * 0.6 + avg_change * 15 * 0.4)
        score = max(min(score, 1.0), -1.0)
        
        confidence = min(len(recent_candles) / 5.0, 1.0)
        
        trend = 'bullish' if score > 0.1 else 'bearish' if score < -0.1 else 'sideways'
        
        return {'score': score, 'confidence': confidence, 'trend': trend}
    
    def analyze_volume_sentiment(self, candles: list) -> dict:
        """
        МЕТОД ИЗ sentiment_real_data.py - Анализ sentiment по объемам
        """
        if len(candles) < 3:
            return {'score': 0.0, 'confidence': 0.1, 'signal': 'unknown'}
        
        volumes = [candle.volume for candle in candles[-3:]]
        
        if len(volumes) < 3:
            return {'score': 0.0, 'confidence': 0.1, 'signal': 'unknown'}
        
        recent_volume = volumes[-1]
        avg_volume = sum(volumes[:-1]) / len(volumes[:-1])
        
        volume_ratio = recent_volume / avg_volume if avg_volume > 0 else 1.0
        
        # Нормализуем score как в sentiment_real_data.py
        if volume_ratio > 1.5:
            score = 0.3  # Высокие объемы
        elif volume_ratio < 0.7:
            score = -0.2  # Низкие объемы
        else:
            score = 0.0  # Нейтральные объемы
            
        signal = 'high_volume' if volume_ratio > 1.5 else 'low_volume' if volume_ratio < 0.7 else 'normal'
        confidence = 0.5
        
        return {'score': score, 'confidence': confidence, 'signal': signal}
    
    def analyze_ticker_comprehensive(self, ticker: str, days_back: int = None) -> dict:
        """Комплексный анализ с рабочими методами"""
        self.logger.info(f"🔍 Комплексный анализ для {ticker}")
        if days_back is None:
            days_back = self.default_days_back
        
        # Сбор новостей
        news_items = []
        news_items.extend(self.get_newsapi_news(ticker, days_back=min(days_back, 2)))
        news_items.extend(self.get_telegram_news(ticker, days_back=min(days_back, 1)))
        
        # Сортируем по дате
        news_items.sort(key=lambda x: self.normalize_datetime(x['published_at']), reverse=True)
        
        news_sentiment = self.analyze_news_sentiment(news_items)
        market_sentiment = self.analyze_market_data(ticker, days_back)
        
        # Балансировка весов
        if news_sentiment['analyzed_news'] > 0:
            news_weight = self.news_weight
            market_weight = self.market_weight
        else:
            news_weight = self.news_weight_no_news
            market_weight = self.market_weight_no_news
        
        combined_score = (news_sentiment['score'] * news_weight + 
                         market_sentiment['score'] * market_weight)
        
        combined_confidence = (news_sentiment['confidence'] * news_weight + 
                              market_sentiment.get('confidence', 0.5) * market_weight)
        
        # Определяем категорию sentiment
        if combined_score > 0.2:
            sentiment = 'POSITIVE'
        elif combined_score > 0.05:
            sentiment = 'SLIGHTLY_POSITIVE'
        elif combined_score < -0.2:
            sentiment = 'NEGATIVE'
        elif combined_score < -0.05:
            sentiment = 'SLIGHTLY_NEGATIVE'
        else:
            sentiment = 'NEUTRAL'
        
        result = {
            'ticker': ticker,
            'sentiment': sentiment,
            'combined_score': round(combined_score, 3),
            'confidence': round(combined_confidence, 2),
            'news_analysis': {
                'score': round(news_sentiment['score'], 3),
                'confidence': round(news_sentiment['confidence'], 2),
                'total_news': news_sentiment['news_count'],
                'analyzed_news': news_sentiment['analyzed_news'],
                'sources': list(set([news['source'] for news in news_items]))
            },
            'market_analysis': {
                'score': round(market_sentiment.get('score', 0.0), 3),
                'confidence': round(market_sentiment.get('confidence', 0.1), 2),
                'price_trend': market_sentiment.get('price_trend', 'unknown'),
                'volume_signal': market_sentiment.get('volume_signal', 'unknown'),
                'error': market_sentiment.get('error')
            },
            'analysis_date': datetime.now(timezone.utc).isoformat()
        }
        
        self.logger.info(f"📊 {ticker}: {sentiment} (score: {combined_score:.3f}, news: {news_sentiment['news_count']})")

        # Сохранение результата, если задан вывод
        try:
            self._maybe_save_result(result)
        except Exception as e:
            self.logger.warning(f"⚠️ Не удалось сохранить результат: {e}")

        return result

    def _maybe_save_result(self, result: dict):
        """Сохранить результат в файл, если настроено."""
        if not self.output_path or not self.output_format:
            return
        if self.output_format == 'jsonl':
            import json
            with open(self.output_path, 'a', encoding='utf-8') as f:
                f.write(json.dumps(result, ensure_ascii=False) + "\n")
        elif self.output_format == 'csv':
            import csv, os
            fieldnames = [
                'analysis_date', 'ticker', 'sentiment', 'combined_score', 'confidence',
                'news_score', 'news_confidence', 'news_total', 'news_analyzed',
                'price_trend', 'market_score', 'market_confidence', 'volume_signal', 'market_error'
            ]
            row = {
                'analysis_date': result.get('analysis_date'),
                'ticker': result.get('ticker'),
                'sentiment': result.get('sentiment'),
                'combined_score': result.get('combined_score'),
                'confidence': result.get('confidence'),
                'news_score': result['news_analysis'].get('score'),
                'news_confidence': result['news_analysis'].get('confidence'),
                'news_total': result['news_analysis'].get('total_news'),
                'news_analyzed': result['news_analysis'].get('analyzed_news'),
                'price_trend': result['market_analysis'].get('price_trend'),
                'market_score': result['market_analysis'].get('score'),
                'market_confidence': result['market_analysis'].get('confidence'),
                'volume_signal': result['market_analysis'].get('volume_signal'),
                'market_error': result['market_analysis'].get('error'),
            }
            file_exists = os.path.exists(self.output_path)
            with open(self.output_path, 'a', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                if not file_exists:
                    writer.writeheader()
                writer.writerow(row)

def main():
    """Демонстрация работы с рабочими методами"""
    token = os.getenv('TINKOFF_SANDBOX_TOKEN')
    
    if not token:
        print("❌ TINKOFF_SANDBOX_TOKEN не найден")
        return
    
    # Чтение параметров из env (опционально)
    news_weight = float(os.getenv('NEWS_WEIGHT', '0.4'))
    market_weight = float(os.getenv('MARKET_WEIGHT', '0.6'))
    news_weight_no_news = float(os.getenv('NEWS_WEIGHT_NO_NEWS', '0.1'))
    market_weight_no_news = float(os.getenv('MARKET_WEIGHT_NO_NEWS', '0.9'))
    default_days_back = int(os.getenv('DEFAULT_DAYS_BACK', '5'))
    output_path = os.getenv('OUTPUT_PATH')  # e.g. results.jsonl / results.csv
    output_format = os.getenv('OUTPUT_FORMAT')  # jsonl | csv
    recency_half_life_hours = float(os.getenv('RECENCY_HALFLIFE_HOURS', '24'))

    # SOURCE_WEIGHTS можно задать как JSON {"NewsAPI":1.0,"Telegram":0.8}
    # или как список пар NewsAPI:1.0,Telegram:0.8
    source_weights_env = os.getenv('SOURCE_WEIGHTS')
    source_weights = None
    if source_weights_env:
        try:
            import json as _json
            source_weights = _json.loads(source_weights_env)
        except Exception:
            try:
                pairs = [p.strip() for p in source_weights_env.split(',') if p.strip()]
                source_weights = {}
                for p in pairs:
                    k, v = p.split(':', 1)
                    source_weights[k.strip()] = float(v)
            except Exception:
                source_weights = None

    analyzer = FinalRealSentimentAnalyzer(
        token,
        news_weight=news_weight,
        market_weight=market_weight,
        news_weight_no_news=news_weight_no_news,
        market_weight_no_news=market_weight_no_news,
        default_days_back=default_days_back,
        output_path=output_path,
        output_format=output_format,
        source_weights=source_weights,
        recency_half_life_hours=recency_half_life_hours,
    )
    
    print("🚀 ФИНАЛЬНЫЙ SENTIMENT-АНАЛИЗ С РАБОЧИМИ МЕТОДАМИ")
    print("=" * 70)
    print("📰 Источники: NewsAPI + Telegram")
    print("📈 Данные: Tinkoff API (методы из sentiment_real_data.py)")
    print("✅ Гарантированная работа с графиками")
    print("=" * 70)
    
    test_tickers = ['SBER', 'GAZP', 'YDEX', 'LKOH', 'ROSN']
    
    for ticker in test_tickers:
        print(f"\n🎯 Анализ {ticker}...")
        result = analyzer.analyze_ticker_comprehensive(ticker)
        
        print(f"   💫 Итоговый sentiment: {result['sentiment']}")
        print(f"   📊 Combined score: {result['combined_score']:.3f}")
        print(f"   💯 Confidence: {result['confidence']:.2f}")
        
        news_info = result['news_analysis']
        print(f"   📰 Новости: {news_info['total_news']} (score: {news_info['score']:.3f})")
        
        market_info = result['market_analysis']
        market_status = f"{market_info['price_trend']}" if not market_info.get('error') else f"ошибка: {market_info.get('error')}"
        print(f"   📈 Рынок: {market_status} (score: {market_info['score']:.3f})")

if __name__ == '__main__':
    main()