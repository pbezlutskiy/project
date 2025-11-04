import asyncio
import logging
import os
import requests
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from dotenv import load_dotenv
from newsapi import NewsApiClient
from bs4 import BeautifulSoup
from telethon import TelegramClient
from tinkoff.invest import AsyncClient, CandleInterval
from tinkoff.invest.services import InstrumentsService
import aiohttp

# Загрузка переменных окружения
load_dotenv()

class RealNewsSentiment:
    def __init__(self):
        # Настройка логирования
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger('RealNewsSentiment')
        
        # Инициализация API клиентов
        self.setup_apis()
        
        # Словарь для перевода названий компаний
        self.company_names = {
            'SBER': ['сбербанк', 'sber', 'сбер'],
            'GAZP': ['газпром', 'gazprom', 'gazp'],
            'LKOH': ['лукойл', 'lukoil', 'lkh'],
            'ROSN': ['роснефть', 'rosneft', 'rosn'],
            'YDEX': ['yandex', 'яндекс', 'ydex'],
            'VTBR': ['втб', 'vtb', 'втб банк'],
            'TATN': ['татнефть', 'tatneft', 'tatn'],
            'GMKN': ['норильский никель', 'nornickel', 'gmkn'],
            'PLZL': ['полюс', 'polyus', 'plzl'],
            'MGNT': ['магнит', 'magnit', 'mgnt']
        }
        
        # Telegram каналы для мониторинга
        self.telegram_channels = [
            'stocksi',
            'mindnews', 
            'newssmartlab',
            'markettwits',
            'bbbreaking'
        ]
        
    def setup_apis(self):
        """Инициализация всех API клиентов"""
        try:
            # Tinkoff API
            self.tinkoff_token = os.getenv('TINKOFF_SANDBOX_TOKEN')
            if not self.tinkoff_token:
                self.logger.warning("❌ Tinkoff API токен не найден")
            
            # NewsAPI
            self.newsapi_key = os.getenv('NEWSAPI_KEY')
            if self.newsapi_key:
                self.newsapi = NewsApiClient(api_key=self.newsapi_key)
                self.logger.info("✅ NewsAPI инициализирован")
            else:
                self.newsapi = None
                self.logger.warning("❌ NewsAPI ключ не найден")
            
            # Telegram API
            self.telegram_api_id = os.getenv('TELEGRAM_API_ID')
            self.telegram_api_hash = os.getenv('TELEGRAM_API_HASH')
            if self.telegram_api_id and self.telegram_api_hash:
                self.telegram_client = TelegramClient(
                    'news_session', 
                    int(self.telegram_api_id), 
                    self.telegram_api_hash
                )
                self.logger.info("✅ Telegram клиент инициализирован")
            else:
                self.telegram_client = None
                self.logger.warning("❌ Telegram API данные не найдены")
                
        except Exception as e:
            self.logger.error(f"❌ Ошибка инициализации API: {e}")

    async def ensure_telegram_connected(self):
        """Обеспечиваем подключение Telegram"""
        if not self.telegram_client:
            return False
            
        try:
            if not self.telegram_client.is_connected():
                await self.telegram_client.start()
                self.logger.info("✅ Telegram подключен")
            return True
        except Exception as e:
            self.logger.error(f"❌ Ошибка подключения Telegram: {e}")
            return False

    async def get_tinkoff_instrument_info(self, ticker: str) -> Optional[Dict]:
        """Получение информации об инструменте через Tinkoff API"""
        try:
            async with AsyncClient(self.tinkoff_token) as client:
                instruments: InstrumentsService = client.instruments
                
                response = await instruments.shares()
                
                for instrument in response.instruments:
                    if instrument.ticker == ticker:
                        self.logger.info(f"✅ Найден FIGI для {ticker}: {instrument.figi}")
                        return {
                            'figi': instrument.figi,
                            'name': instrument.name,
                            'currency': instrument.currency,
                            'lot': instrument.lot,
                            'ticker': instrument.ticker
                        }
                
                self.logger.warning(f"⚠️ Инструмент {ticker} не найден в акциях")
                return None
                
        except Exception as e:
            self.logger.error(f"❌ Ошибка получения данных {ticker}: {e}")
            return None

    async def get_market_sentiment(self, figi: str, ticker: str) -> Dict:
        """Анализ рыночного настроения на основе свечных данных"""
        try:
            async with AsyncClient(self.tinkoff_token) as client:
                to_date = datetime.now()
                from_date = to_date - timedelta(days=2)
                
                candles_response = await client.get_all_candles(
                    figi=figi,
                    from_=from_date,
                    to=to_date,
                    interval=CandleInterval.CANDLE_INTERVAL_HOUR
                )
                
                candles_list = []
                async for candle in candles_response:
                    candles_list.append(candle)
                
                self.logger.info(f"📈 Загружено {len(candles_list)} свечей для {ticker}")
                
                if len(candles_list) < 2:
                    return {'sentiment': 0.0, 'trend': 'unknown', 'confidence': 0.1}
                
                # Анализ тренда
                first_close = self.get_price(candles_list[0].close)
                last_close = self.get_price(candles_list[-1].close)
                
                if first_close == 0:
                    return {'sentiment': 0.0, 'trend': 'unknown', 'confidence': 0.1}
                
                price_change = (last_close - first_close) / first_close
                
                # Анализ волатильности
                prices = [self.get_price(c.close) for c in candles_list]
                volatility = (max(prices) - min(prices)) / min(prices) if min(prices) > 0 else 0
                
                # Определение sentiment
                if price_change > 0.02:
                    sentiment_score = min(price_change * 10, 1.0)
                    trend = 'bullish'
                elif price_change < -0.02:
                    sentiment_score = max(price_change * 10, -1.0)
                    trend = 'bearish'
                else:
                    sentiment_score = price_change * 5
                    trend = 'sideways'
                
                confidence = min(len(candles_list) / 5, 1.0) * (1 - min(volatility, 1.0))
                
                return {
                    'sentiment': round(sentiment_score, 3),
                    'trend': trend,
                    'confidence': round(max(confidence, 0.1), 2)
                }
                
        except Exception as e:
            self.logger.error(f"❌ Ошибка анализа рынка для {ticker}: {e}")
            return {'sentiment': 0.0, 'trend': 'unknown', 'confidence': 0.1}

    def get_price(self, price_obj) -> float:
        """Извлечение цены из объекта"""
        try:
            return float(price_obj.units) + float(price_obj.nano) / 1e9
        except:
            return float(price_obj.units) if hasattr(price_obj, 'units') else 0.0

    def get_newsapi_news(self, ticker: str) -> List[Dict]:
        """Получение новостей через NewsAPI"""
        if not self.newsapi:
            self.logger.info("📰 NewsAPI: API ключ не настроен")
            return []
            
        try:
            news_items = []
            company_keywords = self.company_names.get(ticker, [ticker.lower()])
            
            for keyword in company_keywords[:2]:
                try:
                    articles = self.newsapi.get_everything(
                        q=keyword,
                        language='ru',
                        sort_by='publishedAt',
                        page_size=20
                    )
                    
                    for article in articles.get('articles', []):
                        if article['title'] and article['description']:
                            content = f"{article['title']} {article['description']}"
                            sentiment = self.analyze_text_sentiment(content)
                            
                            news_items.append({
                                'title': article['title'],
                                'source': 'NewsAPI',
                                'content': content,
                                'sentiment': sentiment,
                                'url': article['url'],
                                'published_at': article['publishedAt']
                            })
                            
                except Exception as e:
                    self.logger.warning(f"⚠️ NewsAPI ошибка для {keyword}: {e}")
                    continue
            
            self.logger.info(f"📰 NewsAPI: Найдено {len(news_items)} новостей для {ticker}")
            return news_items
            
        except Exception as e:
            self.logger.error(f"❌ Ошибка NewsAPI: {e}")
            return []

    def get_rbc_news(self, ticker: str) -> List[Dict]:
        """Парсинг новостей с РБК через RSS"""
        try:
            news_items = []
            company_keywords = self.company_names.get(ticker, [ticker.lower()])
            
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            # RSS ленты РБК
            rss_urls = [
                "https://rssexport.rbc.ru/rbcnews/news/30/full.rss",
                "https://rssexport.rbc.ru/rbcnews/news/20/full.rss",  # Экономика
                "https://rssexport.rbc.ru/rbcnews/news/2/full.rss",   # Финансы
            ]
            
            for rss_url in rss_urls:
                try:
                    response = requests.get(rss_url, headers=headers, timeout=10)
                    
                    if response.status_code == 200:
                        soup = BeautifulSoup(response.content, 'xml')
                        items = soup.find_all('item')[:20]
                        
                        for item in items:
                            title = item.find('title')
                            description = item.find('description')
                            
                            if title and description:
                                title_text = title.get_text()
                                desc_text = description.get_text()
                                content = f"{title_text} {desc_text}"
                                
                                # Проверяем упоминание компании
                                if any(key in content.lower() for key in company_keywords):
                                    sentiment = self.analyze_text_sentiment(content)
                                    
                                    news_items.append({
                                        'title': title_text,
                                        'source': 'RBC',
                                        'content': content[:200],
                                        'sentiment': sentiment,
                                        'url': item.find('link').get_text() if item.find('link') else '',
                                        'published_at': item.find('pubDate').get_text() if item.find('pubDate') else ''
                                    })
                except Exception as e:
                    self.logger.warning(f"⚠️ Ошибка RSS {rss_url}: {e}")
                    continue
            
            self.logger.info(f"📰 RBC: Найдено {len(news_items)} новостей для {ticker}")
            return news_items
            
        except Exception as e:
            self.logger.error(f"❌ Ошибка парсинга РБК для {ticker}: {e}")
            return []

    async def get_telegram_news(self, ticker: str) -> List[Dict]:
        """Получение реальных новостей из Telegram каналов"""
        if not self.telegram_client:
            self.logger.info("📱 Telegram: Требуется настройка API")
            return []
            
        # Проверяем подключение
        if not await self.ensure_telegram_connected():
            self.logger.warning("📱 Telegram: Не удалось подключиться")
            return []
            
        try:
            news_items = []
            company_keywords = self.company_names.get(ticker, [ticker.lower()])
            
            for channel in self.telegram_channels:
                try:
                    self.logger.info(f"📱 Проверяем канал: {channel}")
                    entity = await self.telegram_client.get_entity(channel)
                    messages = await self.telegram_client.get_messages(entity, limit=50)  # Уменьшили лимит
                    
                    for message in messages:
                        if message.text:
                            content = message.text
                            # Проверяем упоминание компании в сообщении
                            if any(keyword in content.lower() for keyword in company_keywords):
                                sentiment = self.analyze_text_sentiment(content)
                                
                                # Ограничиваем длину заголовка
                                title = content
                                if len(content) > 100:
                                    title = content[:100] + '...'
                                
                                news_items.append({
                                    'title': title,
                                    'source': f'Telegram ({channel})',
                                    'content': content,
                                    'sentiment': sentiment,
                                    'url': f'https://t.me/{channel}/{message.id}',
                                    'published_at': message.date.isoformat() if message.date else ''
                                })
                                
                except Exception as e:
                    self.logger.warning(f"⚠️ Ошибка канала {channel}: {e}")
                    continue
            
            self.logger.info(f"📱 Telegram: Найдено {len(news_items)} новостей для {ticker}")
            return news_items
            
        except Exception as e:
            self.logger.error(f"❌ Ошибка Telegram для {ticker}: {e}")
            return []

    def analyze_text_sentiment(self, text: str) -> float:
        """Анализ тональности текста"""
        try:
            if not text:
                return 0.0
                
            text_lower = text.lower()
            
            # Позитивные ключевые слова с весами
            positive_words = {
                'рост': 0.8, 'увеличил': 0.9, 'прибыль': 0.7, 'дивиденды': 0.6,
                'рекомендуют': 0.8, 'покупать': 0.9, 'успех': 0.7, 'лидер': 0.6,
                'повышение': 0.8, 'рекорд': 0.9, 'улучшение': 0.7, 'сильный': 0.6,
                'выше ожиданий': 1.0, 'прорыв': 0.8, 'инновации': 0.5, 'успеш': 0.7,
                'прибыль': 0.8, 'доход': 0.6, 'позитив': 0.5, 'увеличивает': 0.8,
                'расширение': 0.7, 'инвестиции': 0.6, 'развитие': 0.5, 'эффективность': 0.6,
                'вырос': 0.8, 'укрепление': 0.7, 'прогресс': 0.6, 'потенциал': 0.5,
                'превысил': 0.8, 'улучшил': 0.7, 'достижение': 0.6
            }
            
            # Негативные ключевые слова с весами
            negative_words = {
                'падение': -0.8, 'снижение': -0.7, 'убыток': -0.9, 'проблемы': -0.6,
                'продавать': -0.9, 'сложности': -0.7, 'риск': -0.6, 'слабый': -0.5,
                'понижение': -0.8, 'кризис': -0.9, 'ухудшение': -0.7, 'просадка': -0.8,
                'ниже ожиданий': -1.0, 'обвал': -1.0, 'банкротство': -1.0, 'сокращение': -0.7,
                'упал': -0.8, 'потеря': -0.7, 'снижает': -0.7, 'проблемы': -0.6,
                'снизил': -0.8, 'ухудшил': -0.7, 'проигрыш': -0.8, 'спад': -0.8,
                'сложности': -0.6, 'опасения': -0.5, 'негатив': -0.6, 'падёт': -0.8
            }
            
            sentiment_score = 0.0
            word_count = 0
            
            # Анализ позитивных слов
            for word, weight in positive_words.items():
                if word in text_lower:
                    sentiment_score += weight
                    word_count += 1
            
            # Анализ негативных слов
            for word, weight in negative_words.items():
                if word in text_lower:
                    sentiment_score += weight
                    word_count += 1
            
            # Нормализация score
            if word_count > 0:
                sentiment_score = sentiment_score / word_count
                sentiment_score = max(-1.0, min(1.0, sentiment_score))
            else:
                sentiment_score = 0.0
            
            return round(sentiment_score, 3)
            
        except Exception as e:
            self.logger.error(f"❌ Ошибка анализа тональности: {e}")
            return 0.0

    def calculate_composite_sentiment(self, news_sentiment: float, market_sentiment: float, 
                                    news_count: int, market_confidence: float) -> Dict:
        """Расчет композитного sentiment с учетом весов"""
        NEWS_WEIGHT = 0.6 if news_count > 0 else 0.0
        MARKET_WEIGHT = 0.4
        
        MIN_NEWS_FOR_CONFIDENCE = 2
        
        news_confidence = min(news_count / MIN_NEWS_FOR_CONFIDENCE, 1.0) if news_count > 0 else 0.0
        overall_confidence = (news_confidence * NEWS_WEIGHT + market_confidence * MARKET_WEIGHT)
        
        if news_count > 0:
            composite_score = (news_sentiment * NEWS_WEIGHT + market_sentiment * MARKET_WEIGHT)
        else:
            composite_score = market_sentiment
            overall_confidence = market_confidence * 0.7
        
        if composite_score > 0.1:
            sentiment_category = "POSITIVE"
        elif composite_score < -0.1:
            sentiment_category = "NEGATIVE"
        else:
            sentiment_category = "NEUTRAL"
        
        return {
            'sentiment': sentiment_category,
            'score': round(composite_score, 3),
            'confidence': round(max(overall_confidence, 0.1), 2),
            'news_score': round(news_sentiment, 3),
            'market_score': round(market_sentiment, 3),
            'news_count': news_count
        }

    def gather_news_sync(self, ticker: str) -> List[Dict]:
        """Сбор новостей из синхронных источников"""
        news_sources = [
            self.get_newsapi_news(ticker),
            self.get_rbc_news(ticker),
        ]
        
        all_news = []
        for news_list in news_sources:
            if isinstance(news_list, list):
                all_news.extend(news_list)
        
        return all_news

    async def analyze_ticker(self, ticker: str) -> Dict:
        """Комплексный анализ для одного тикера"""
        self.logger.info(f"🔍 Комплексный анализ для {ticker}")
        
        instrument_info = await self.get_tinkoff_instrument_info(ticker)
        if not instrument_info:
            return {
                'ticker': ticker,
                'instrument_name': f"Акции {ticker}",
                'sentiment': 'NEUTRAL',
                'composite_score': 0.0,
                'confidence': 0.1,
                'news_count': 0,
                'news_sentiment': 0.0,
                'market_sentiment': 0.0,
                'market_trend': 'unknown',
                'news': []
            }
        
        # Сбор реальных данных
        sync_news = await asyncio.to_thread(self.gather_news_sync, ticker)
        telegram_news = await self.get_telegram_news(ticker)
        market_sentiment = await self.get_market_sentiment(instrument_info['figi'], ticker)
        
        # Объединяем все новости
        all_news = sync_news + telegram_news
        
        # Анализируем sentiment новостей
        news_sentiment = 0.0
        if all_news:
            valid_sentiments = [news['sentiment'] for news in all_news if news.get('sentiment') is not None]
            if valid_sentiments:
                news_sentiment = sum(valid_sentiments) / len(valid_sentiments)
        
        # Расчет композитного sentiment
        composite = self.calculate_composite_sentiment(
            news_sentiment=news_sentiment,
            market_sentiment=market_sentiment['sentiment'],
            news_count=len(all_news),
            market_confidence=market_sentiment['confidence']
        )
        
        result = {
            'ticker': ticker,
            'instrument_name': instrument_info.get('name', f"Акции {ticker}"),
            'sentiment': composite['sentiment'],
            'composite_score': composite['score'],
            'confidence': composite['confidence'],
            'news_count': len(all_news),
            'news_sentiment': composite['news_score'],
            'market_sentiment': composite['market_score'],
            'market_trend': market_sentiment['trend'],
            'news': all_news[:5]
        }
        
        self.logger.info(f"📊 {ticker}: {composite['sentiment']} (score: {composite['score']}, news: {len(all_news)})")
        return result

    async def analyze_multiple_tickers(self, tickers: List[str]) -> List[Dict]:
        """Анализ нескольких тикеров"""
        # Убедимся, что Telegram подключен один раз для всех тикеров
        if self.telegram_client:
            await self.ensure_telegram_connected()
        
        tasks = [self.analyze_ticker(ticker) for ticker in tickers]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        valid_results = []
        for result in results:
            if isinstance(result, Exception):
                self.logger.error(f"❌ Ошибка анализа: {result}")
            else:
                valid_results.append(result)
        
        return valid_results

    async def close_connections(self):
        """Закрытие соединений"""
        if self.telegram_client and self.telegram_client.is_connected():
            await self.telegram_client.disconnect()
            self.logger.info("✅ Telegram соединение закрыто")

    def print_results(self, results: List[Dict]):
        """Красивый вывод результатов"""
        print("\n" + "="*80)
        print("🎯 РЕЗУЛЬТАТЫ SENTIMENT-АНАЛИЗА (ТОЛЬКО РЕАЛЬНЫЕ ДАННЫЕ)")
        print("="*80)
        
        for result in results:
            sentiment_emoji = "🟢" if result['sentiment'] == 'POSITIVE' else "🔴" if result['sentiment'] == 'NEGATIVE' else "⚪"
            print(f"\n{sentiment_emoji} {result['ticker']} ({result['instrument_name']})")
            print(f"   💫 Итоговый sentiment: {result['sentiment']}")
            print(f"   📊 Combined score: {result['composite_score']}")
            print(f"   💯 Confidence: {result['confidence']}")
            print(f"   📰 Новости: {result['news_count']} (score: {result['news_sentiment']})")
            print(f"   📈 Рынок: {result['market_trend']} (score: {result['market_sentiment']})")
            
            if result['news']:
                print(f"   🗞️ Последние новости:")
                for news in result['news']:
                    news_sentiment_icon = "🟢" if news['sentiment'] > 0.1 else "🔴" if news['sentiment'] < -0.1 else "⚪"
                    source = news['source'][:20] + '...' if len(news['source']) > 20 else news['source']
                    title = news['title'][:70] + '...' if len(news['title']) > 70 else news['title']
                    print(f"      {news_sentiment_icon} [{source}] {title}")

async def main():
    """Основная функция"""
    print("🚀 SENTIMENT-АНАЛИЗ С РЕАЛЬНЫМИ НОВОСТЯМИ")
    print("="*80)
    print("📰 Реальные источники новостей: NewsAPI, RBC, Telegram каналы")
    print("📈 Источники данных: Tinkoff API (реальные рыночные данные)")
    print("📱 Telegram каналы: Stocksi, Mindnews, Smartlab, MarketTwits, BBBreaking")
    print("="*80)
    
    analyzer = RealNewsSentiment()
    
    tickers = ['SBER', 'GAZP', 'YDEX', 'LKOH', 'ROSN']
    
    try:
        results = await analyzer.analyze_multiple_tickers(tickers)
        analyzer.print_results(results)
        
    except Exception as e:
        print(f"❌ Критическая ошибка: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        # Всегда закрываем соединения
        await analyzer.close_connections()

if __name__ == "__main__":
    asyncio.run(main())