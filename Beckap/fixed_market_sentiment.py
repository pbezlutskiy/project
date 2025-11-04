# fixed_sentiment_analyzer.py
"""
ИСПРАВЛЕННЫЙ SENTIMENT-АНАЛИЗ С РЕАЛЬНЫМИ НОВОСТЯМИ
Исправлены проблемы времени и асинхронности
"""

import os
import logging
import requests
import asyncio
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from tinkoff.invest import Client, CandleInterval
from tinkoff.invest.utils import now
import aiohttp
import xml.etree.ElementTree as ET
from dateutil import parser

load_dotenv()

class FixedSentimentAnalyzer:
    """
    Исправленный анализатор с работающей асинхронностью и правильным временем
    """
    
    def __init__(self, token: str):
        self.token = token
        self.setup_logging()
        
        # Ключевые слова для анализа
        self.positive_words = [
            'рост', 'прибыль', 'увеличивает', 'покупка', 'рекомендуют', 'лидер',
            'выше', 'сильный', 'успех', 'доход', 'дивиденды', 'превышение',
            'оптимизм', 'восстановление', 'прорыв', 'рекорд', 'улучшение', 'укрепление',
            'позитивный', 'выгода', 'преимущество', 'успешный', 'прогресс'
        ]
        
        self.negative_words = [
            'падение', 'убыток', 'снижает', 'продажа', 'опасения', 'слабый',
            'ниже', 'сложности', 'проблемы', 'ухудшение', 'обвал', 'коррекция',
            'риски', 'неопределенность', 'просадка', 'дефицит', 'санкции', 'сокращение',
            'негативный', 'потери', 'угрозы', 'кризис', 'снижение'
        ]
    
    def setup_logging(self):
        """Настройка логирования"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger('FixedSentiment')
    
    async def get_newsapi_news(self, ticker: str, days_back: int = 2) -> list:
        """
        Асинхронное получение новостей через NewsAPI
        """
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
            params = {
                'q': company_name,
                'language': 'ru',
                'sortBy': 'publishedAt',
                'pageSize': 20,
                'apiKey': newsapi_key
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(url, params=params, timeout=10) as response:
                    if response.status == 200:
                        data = await response.json()
                        articles = data.get('articles', [])
                        
                        # Исправление проблемы времени - все даты в UTC
                        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_back)
                        
                        for article in articles:
                            pub_date_str = article.get('publishedAt', '')
                            
                            try:
                                # Приводим все даты к aware формату с временной зоной
                                pub_date = parser.isoparse(pub_date_str)
                                if pub_date.tzinfo is None:
                                    pub_date = pub_date.replace(tzinfo=timezone.utc)
                            except:
                                continue
                            
                            if pub_date < cutoff_date:
                                continue
                            
                            news_items.append({
                                'source': article.get('source', {}).get('name', 'NewsAPI'),
                                'title': article.get('title', ''),
                                'content': article.get('description', ''),
                                'published_at': pub_date,
                                'url': article.get('url', '')
                            })
                        
            self.logger.info(f"📰 NewsAPI: Найдено {len(news_items)} новостей для {ticker}")
            
        except Exception as e:
            self.logger.warning(f"NewsAPI error: {e}")
            
        return news_items
    
    async def get_finam_news(self, ticker: str, days_back: int = 3) -> list:
        """
        Асинхронное получение новостей с Finam
        """
        news_items = []
        
        try:
            rss_url = "https://www.finam.ru/pub/ms/rss/news"
            
            async with aiohttp.ClientSession() as session:
                async with session.get(rss_url, timeout=10) as response:
                    if response.status == 200:
                        content = await response.text()
                        root = ET.fromstring(content)
                        
                        # Исправление проблемы времени
                        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_back)
                        
                        for item in root.findall('.//item'):
                            title = item.find('title').text if item.find('title') is not None else ""
                            description = item.find('description').text if item.find('description') is not None else ""
                            pub_date_str = item.find('pubDate').text if item.find('pubDate') is not None else ""
                            
                            try:
                                # Парсим дату и делаем ее aware
                                pub_date = parser.parse(pub_date_str)
                                if pub_date.tzinfo is None:
                                    pub_date = pub_date.replace(tzinfo=timezone.utc)
                            except:
                                continue
                            
                            if pub_date < cutoff_date:
                                continue
                            
                            if self.is_ticker_mentioned(ticker, title + description):
                                news_items.append({
                                    'source': 'Finam',
                                    'title': title,
                                    'content': description,
                                    'published_at': pub_date,
                                    'url': item.find('link').text if item.find('link') is not None else ""
                                })
                        
            self.logger.info(f"📰 Finam: Найдено {len(news_items)} новостей для {ticker}")
            
        except Exception as e:
            self.logger.warning(f"Finam news error: {e}")
            
        return news_items
    
    async def get_investing_com_news(self, ticker: str, days_back: int = 2) -> list:
        """
        Асинхронное получение новостей с Investing.com
        """
        news_items = []
        
        try:
            rss_url = "https://ru.investing.com/rss/news_25.rss"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.get(rss_url, headers=headers, timeout=10) as response:
                    if response.status == 200:
                        content = await response.text()
                        root = ET.fromstring(content)
                        
                        # Исправление проблемы времени
                        cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_back)
                        
                        for item in root.findall('.//item'):
                            title = item.find('title').text if item.find('title') is not None else ""
                            description = item.find('description').text if item.find('description') is not None else ""
                            pub_date_str = item.find('pubDate').text if item.find('pubDate') is not None else ""
                            
                            try:
                                pub_date = parser.parse(pub_date_str)
                                if pub_date.tzinfo is None:
                                    pub_date = pub_date.replace(tzinfo=timezone.utc)
                            except:
                                continue
                            
                            if pub_date < cutoff_date:
                                continue
                            
                            if self.is_ticker_mentioned(ticker, title + description):
                                news_items.append({
                                    'source': 'Investing.com',
                                    'title': title,
                                    'content': description,
                                    'published_at': pub_date,
                                    'url': item.find('link').text if item.find('link') is not None else ""
                                })
                        
            self.logger.info(f"📰 Investing.com: Найдено {len(news_items)} новостей для {ticker}")
            
        except Exception as e:
            self.logger.warning(f"Investing.com news error: {e}")
            
        return news_items
    
    async def get_telegram_news(self, ticker: str, days_back: int = 1) -> list:
        """
        Асинхронное получение новостей из Telegram каналов
        """
        news_items = []
        
        try:
            # Проверяем наличие telethon
            try:
                from telethon import TelegramClient
                from telethon.tl.types import Message
                
                api_id = os.getenv('TELEGRAM_API_ID')
                api_hash = os.getenv('TELEGRAM_API_HASH')
                
                if not api_id or not api_hash:
                    self.logger.info("📱 Telegram: API credentials not configured")
                    return news_items
                
                # Список финансовых каналов
                telegram_channels = [
                    'stocksi', 'mindnews', 'newssmartlab', 
                    'markettwits', 'bbbreaking', 'rusbonds'
                ]
                
                # Исправление проблемы времени
                cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_back)
                
                async with TelegramClient('session_name', api_id, api_hash) as client:
                    for channel in telegram_channels:
                        try:
                            self.logger.info(f"📱 Проверяем канал: {channel}")
                            messages = await client.get_messages(channel, limit=20)
                            
                            for message in messages:
                                if not isinstance(message, Message) or not message.text:
                                    continue
                                
                                # Проверяем дату сообщения
                                if message.date.replace(tzinfo=timezone.utc) < cutoff_date:
                                    continue
                                
                                if self.is_ticker_mentioned(ticker, message.text):
                                    news_items.append({
                                        'source': f'Telegram-{channel}',
                                        'title': message.text[:100] + '...' if len(message.text) > 100 else message.text,
                                        'content': message.text,
                                        'published_at': message.date.replace(tzinfo=timezone.utc),
                                        'url': f'https://t.me/{channel}/{message.id}'
                                    })
                                    
                        except Exception as e:
                            self.logger.warning(f"Ошибка канала {channel}: {e}")
                            continue
                
                self.logger.info(f"📱 Telegram: Найдено {len(news_items)} новостей для {ticker}")
                
            except ImportError:
                self.logger.info("📱 Telethon не установлен")
                
        except Exception as e:
            self.logger.warning(f"Telegram error: {e}")
            
        return news_items
    
    def get_company_name(self, ticker: str) -> str:
        """Получение названия компании по тикеру"""
        company_map = {
            'SBER': 'Сбербанк',
            'GAZP': 'Газпром',
            'YDEX': 'Яндекс',
            'LKOH': 'Лукойл', 
            'ROSN': 'Роснефть',
            'VTBR': 'ВТБ',
            'TATN': 'Татнефть',
            'GMKN': 'Норильский никель'
        }
        return company_map.get(ticker, '')
    
    def is_ticker_mentioned(self, ticker: str, text: str) -> bool:
        """Проверяет упоминание тикера в тексте"""
        if not text:
            return False
            
        text_lower = text.lower()
        
        # Прямое упоминание тикера
        if ticker.lower() in text_lower:
            return True
        
        # Упоминание названия компании
        company_name = self.get_company_name(ticker)
        if company_name and company_name.lower() in text_lower:
            return True
        
        # Ключевые слова для тикеров
        ticker_keywords = {
            'SBER': ['сбербанк', 'сбер'],
            'GAZP': ['газпром', 'газ'],
            'YDEX': ['яндекс', 'yandex'],
            'LKOH': ['лукойл', 'lukoil'],
            'ROSN': ['роснефть', 'rosneft'],
            'VTBR': ['втб', 'vtb']
        }
        
        keywords = ticker_keywords.get(ticker, [])
        for keyword in keywords:
            if keyword in text_lower:
                return True
                
        return False
    
    def analyze_news_sentiment(self, news_items: list) -> dict:
        """Анализ тональности новостей"""
        if not news_items:
            return {'score': 0.0, 'confidence': 0.1, 'news_count': 0, 'analyzed_news': 0}
        
        total_score = 0.0
        analyzed_count = 0
        
        for news in news_items:
            text = f"{news['title']} {news['content']}".lower()
            
            positive_matches = sum(1 for word in self.positive_words if word in text)
            negative_matches = sum(1 for word in self.negative_words if word in text)
            
            total_matches = positive_matches + negative_matches
            
            if total_matches > 0:
                news_score = (positive_matches - negative_matches) / total_matches
                total_score += news_score
                analyzed_count += 1
        
        if analyzed_count > 0:
            avg_score = total_score / analyzed_count
            confidence = min(analyzed_count / 3.0, 1.0)
        else:
            avg_score = 0.0
            confidence = 0.1
        
        return {
            'score': avg_score,
            'confidence': confidence,
            'news_count': len(news_items),
            'analyzed_news': analyzed_count
        }
    
    def analyze_market_data(self, ticker: str, days_back: int = 7) -> dict:
        """
        Синхронный анализ рыночных данных Tinkoff API
        Исправлена проблема с асинхронным генератором
        """
        try:
            with Client(self.token) as client:
                # Получаем FIGI по тикеру
                figi = self.get_figi_by_ticker(client, ticker)
                if not figi:
                    return {'score': 0.0, 'confidence': 0.1, 'error': 'FIGI not found'}
                
                # Получаем дневные данные - СИНХРОННО
                daily_data = self.get_historical_data_sync(client, figi, days_back, CandleInterval.CANDLE_INTERVAL_DAY)
                
                if not daily_data:
                    return {'score': 0.0, 'confidence': 0.1, 'error': 'No data'}
                
                # Анализ ценового тренда
                price_analysis = self.analyze_price_trend(daily_data)
                
                # Анализ объемов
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
    
    def get_figi_by_ticker(self, client, ticker: str) -> str:
        """Получение FIGI по тикеру"""
        try:
            response = client.instruments.find_instrument(query=ticker)
            
            for instrument in response.instruments:
                if instrument.ticker == ticker:
                    self.logger.info(f"✅ Найден FIGI для {ticker}: {instrument.figi}")
                    return instrument.figi
                    
        except Exception as e:
            self.logger.error(f"Ошибка поиска FIGI для {ticker}: {e}")
            
        return ""
    
    def get_historical_data_sync(self, client, figi: str, days_back: int, interval: CandleInterval) -> list:
        """
        Синхронное получение исторических данных
        """
        try:
            to_date = now()
            from_date = to_date - timedelta(days=days_back)
            
            # Синхронный вызов - конвертируем генератор в список
            candles = client.get_all_candles(
                figi=figi,
                from_=from_date,
                to=to_date,
                interval=interval
            )
            
            candle_list = list(candles)  # Конвертируем генератор в список
            self.logger.info(f"📈 Загружено {len(candle_list)} свечей")
            return candle_list
            
        except Exception as e:
            self.logger.error(f"Ошибка загрузки данных: {e}")
            return []
    
    async def analyze_ticker_comprehensive(self, ticker: str, days_back: int = 5) -> dict:
        """
        Комплексный анализ: новости + рыночные данные
        Теперь полностью асинхронный для новостей
        """
        self.logger.info(f"🔍 Комплексный анализ для {ticker}")
        
        # 1. Асинхронный сбор новостей из всех источников
        news_tasks = [
            self.get_newsapi_news(ticker, days_back=min(days_back, 2)),
            self.get_finam_news(ticker, days_back=min(days_back, 3)),
            self.get_investing_com_news(ticker, days_back=min(days_back, 2)),
            self.get_telegram_news(ticker, days_back=min(days_back, 1))
        ]
        
        news_results = await asyncio.gather(*news_tasks, return_exceptions=True)
        
        # Собираем все новости
        news_items = []
        for result in news_results:
            if isinstance(result, list):
                news_items.extend(result)
            elif isinstance(result, Exception):
                self.logger.warning(f"Ошибка при сборе новостей: {result}")
        
        news_sentiment = self.analyze_news_sentiment(news_items)
        
        # 2. Синхронный анализ рыночных данных (Tinkoff API синхронный)
        market_sentiment = self.analyze_market_data(ticker, days_back)
        
        # 3. Комбинируем результаты
        if news_sentiment['analyzed_news'] > 0:
            news_weight = 0.4
            market_weight = 0.6
        else:
            news_weight = 0.1
            market_weight = 0.9
        
        combined_score = (news_sentiment['score'] * news_weight + 
                         market_sentiment['score'] * market_weight)
        
        combined_confidence = (news_sentiment['confidence'] * news_weight + 
                              market_sentiment.get('confidence', 0.5) * market_weight)
        
        # Определяем категорию sentiment
        if combined_score > 0.25:
            sentiment = 'STRONG_POSITIVE'
        elif combined_score > 0.1:
            sentiment = 'POSITIVE'
        elif combined_score < -0.25:
            sentiment = 'STRONG_NEGATIVE'
        elif combined_score < -0.1:
            sentiment = 'NEGATIVE'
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
            'analysis_date': datetime.now(timezone.utc).isoformat(),
            'sample_news': news_items[:5]  # Примеры новостей для отладки
        }
        
        self.logger.info(f"📊 {ticker}: {sentiment} (score: {combined_score:.3f}, news: {news_sentiment['news_count']})")
        
        return result
    
    def analyze_price_trend(self, candles: list) -> dict:
        """Анализ ценового тренда"""
        if len(candles) < 3:
            return {'score': 0.0, 'confidence': 0.1, 'trend': 'unknown'}
        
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
        
        score = (green_ratio * 0.6 + avg_change * 15 * 0.4)
        score = max(min(score, 1.0), -1.0)
        
        confidence = min(len(recent_candles) / 5.0, 1.0)
        
        trend = 'bullish' if score > 0.1 else 'bearish' if score < -0.1 else 'sideways'
        
        return {'score': score, 'confidence': confidence, 'trend': trend}
    
    def analyze_volume_sentiment(self, candles: list) -> dict:
        """Анализ sentiment по объемам"""
        if len(candles) < 3:
            return {'score': 0.0, 'confidence': 0.1, 'signal': 'unknown'}
        
        volumes = [candle.volume for candle in candles[-3:]]
        current_volume = volumes[-1] if volumes else 0
        avg_volume = sum(volumes[:-1]) / len(volumes[:-1]) if len(volumes) > 1 else current_volume
        
        if avg_volume > 0:
            volume_ratio = current_volume / avg_volume
            score = min(volume_ratio - 1.0, 1.0) * 0.5
        else:
            score = 0.0
        
        signal = 'high_volume' if volume_ratio > 1.5 else 'low_volume' if volume_ratio < 0.7 else 'normal'
        confidence = 0.5
        
        return {'score': score, 'confidence': confidence, 'signal': signal}

async def main():
    """Асинхронная демонстрация работы"""
    token = os.getenv('TINKOFF_SANDBOX_TOKEN')
    
    if not token:
        print("❌ TINKOFF_SANDBOX_TOKEN не найден")
        return
    
    analyzer = FixedSentimentAnalyzer(token)
    
    print("🚀 SENTIMENT-АНАЛИЗ С РЕАЛЬНЫМИ НОВОСТЯМИ (ИСПРАВЛЕННЫЙ)")
    print("=" * 80)
    print("📰 Источники новостей: NewsAPI, Finam, Investing.com, Telegram")
    print("📈 Источники данных: Tinkoff API")
    print("⚡ Режим: Асинхронные новости + Синхронные рыночные данные")
    print("=" * 80)
    
    # Тестируем ключевые тикеры
    test_tickers = ['SBER', 'GAZP', 'YDEX', 'LKOH', 'ROSN']
    
    for ticker in test_tickers:
        print(f"\n🎯 Анализ {ticker}...")
        result = await analyzer.analyze_ticker_comprehensive(ticker)
        
        print(f"   💫 Итоговый sentiment: {result['sentiment']}")
        print(f"   📊 Combined score: {result['combined_score']:.3f}")
        print(f"   💯 Confidence: {result['confidence']:.2f}")
        
        news_info = result['news_analysis']
        print(f"   📰 Новости: {news_info['total_news']} (score: {news_info['score']:.3f})")
        if news_info['sources']:
            print(f"   🔗 Источники: {', '.join(news_info['sources'])}")
        
        market_info = result['market_analysis']
        print(f"   📈 Рынок: {market_info['price_trend']} (score: {market_info['score']:.3f})")
        
        # Показываем примеры новостей
        if result.get('sample_news'):
            print(f"   🗞️ Примеры новостей:")
            for i, news in enumerate(result['sample_news'][:3], 1):
                sentiment_icon = "🟢" if any(word in news['title'].lower() for word in analyzer.positive_words) else "🔴" if any(word in news['title'].lower() for word in analyzer.negative_words) else "⚪"
                print(f"      {sentiment_icon} [{news['source']}] {news['title'][:60]}...")

if __name__ == '__main__':
    # Запускаем асинхронную main
    asyncio.run(main())