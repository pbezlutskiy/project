# sentiment_real_data.py
"""
SENTIMENT-АНАЛИЗ НА РЕАЛЬНЫХ ДАННЫХ TINKOFF API
Упрощенная версия без сложных модулей
"""

import os
import logging
from datetime import datetime, timedelta
from dotenv import load_dotenv
from tinkoff.invest import Client, CandleInterval
from tinkoff.invest.utils import now

load_dotenv()

class RealDataSentimentAnalyzer:
    """
    Анализатор сентимента на реальных данных Tinkoff API
    Использует исторические свечи как индикатор настроения
    """
    
    def __init__(self, token: str):
        self.token = token
        self.setup_logging()
        
        # Ключевые слова для анализа (можно расширить)
        self.positive_words = ['рост', 'прибыль', 'увеличивает', 'покупка', 'рекомендуют']
        self.negative_words = ['падение', 'убыток', 'снижает', 'продажа', 'опасения']
        
    def setup_logging(self):
        """Настройка логирования"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger('RealDataSentiment')
    
    def analyze_ticker_sentiment(self, ticker: str, days_back: int = 7) -> dict:
        """
        Анализ сентимента на основе реальных рыночных данных
        
        Args:
            ticker: Тикер акции (SBER, GAZP, etc)
            days_back: За сколько дней анализировать
            
        Returns:
            Результат анализа сентимента
        """
        self.logger.info(f"🔍 Анализ сентимента для {ticker}")
        
        try:
            with Client(self.token) as client:
                # 1. Получаем FIGI по тикеру
                figi = self.get_figi_by_ticker(client, ticker)
                if not figi:
                    return self.create_neutral_result(f"FIGI не найден для {ticker}")
                
                # 2. Получаем исторические данные
                price_data = self.get_historical_data(client, figi, days_back)
                if not price_data:
                    return self.create_neutral_result(f"Нет данных для {ticker}")
                
                # 3. Анализируем ценовое движение
                price_sentiment = self.analyze_price_movement(price_data)
                
                # 4. Анализируем объемы
                volume_sentiment = self.analyze_volume_pattern(price_data)
                
                # 5. Комбинируем результаты
                final_sentiment = self.combine_analysis(price_sentiment, volume_sentiment)
                
                self.logger.info(f"📊 {ticker}: {final_sentiment['sentiment']} "
                               f"(score: {final_sentiment['score']:.3f})")
                
                return final_sentiment
                
        except Exception as e:
            self.logger.error(f"❌ Ошибка анализа {ticker}: {e}")
            return self.create_neutral_result(str(e))
    
    def get_figi_by_ticker(self, client, ticker: str) -> str:
        """Получение FIGI по тикеру"""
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
    
    def get_historical_data(self, client, figi: str, days_back: int) -> list:
        """Получение исторических данных (часовые свечи, минимум 50)."""
        try:
            to_date = now()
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
                    interval=CandleInterval.CANDLE_INTERVAL_HOUR
                )
                candle_list = list(candles)
                if len(candle_list) >= needed:
                    break
                window_hours *= 2
                attempts += 1

            self.logger.info(f"📈 Загружено {len(candle_list)} свечей")
            return candle_list
            
        except Exception as e:
            self.logger.error(f"Ошибка загрузки данных: {e}")
            return []
    
    def analyze_price_movement(self, candles: list) -> dict:
        """Анализ ценового движения"""
        if len(candles) < 2:
            return {'score': 0.0, 'trend': 'neutral'}
        
        # Анализ тренда по последним 5 свечам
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
        
        # Расчет скора на основе количества зеленых свечей и общего изменения
        green_ratio = green_candles / len(recent_candles)
        avg_change = total_change / len(recent_candles)
        
        # Комбинированный score
        score = (green_ratio * 0.7 + avg_change * 10 * 0.3)
        score = max(min(score, 1.0), -1.0)  # Ограничиваем от -1 до 1
        
        return {
            'score': score,
            'trend': 'bullish' if score > 0.1 else 'bearish' if score < -0.1 else 'neutral',
            'green_candles': green_candles,
            'total_candles': len(recent_candles)
        }
    
    def analyze_volume_pattern(self, candles: list) -> dict:
        """Анализ паттернов объема"""
        if len(candles) < 3:
            return {'score': 0.0, 'signal': 'neutral'}
        
        # Анализируем объемы последних свечей
        volumes = [candle.volume for candle in candles[-3:]]
        
        if len(volumes) < 3:
            return {'score': 0.0, 'signal': 'neutral'}
        
        # Простая логика: растущие объемы на росте = позитивно
        recent_volume = volumes[-1]
        avg_volume = sum(volumes[:-1]) / len(volumes[:-1])
        
        volume_ratio = recent_volume / avg_volume if avg_volume > 0 else 1.0
        
        # Нормализуем score
        if volume_ratio > 1.5:
            score = 0.3  # Высокие объемы
        elif volume_ratio < 0.7:
            score = -0.2  # Низкие объемы
        else:
            score = 0.0  # Нейтральные объемы
            
        return {
            'score': score,
            'signal': 'high_volume' if volume_ratio > 1.5 else 'low_volume' if volume_ratio < 0.7 else 'normal',
            'volume_ratio': volume_ratio
        }
    
    def combine_analysis(self, price_analysis: dict, volume_analysis: dict) -> dict:
        """Комбинирование анализа цены и объемов"""
        price_score = price_analysis['score']
        volume_score = volume_analysis['score']
        
        # Взвешенная комбинация (цена важнее объемов)
        final_score = price_score * 0.8 + volume_score * 0.2
        
        # Определяем категорию
        if final_score > 0.2:
            sentiment = 'POSITIVE'
        elif final_score < -0.2:
            sentiment = 'NEGATIVE'
        else:
            sentiment = 'NEUTRAL'
        
        # Уверенность основана на абсолютном значении скора
        confidence = min(abs(final_score) * 2, 1.0)
        
        return {
            'sentiment': sentiment,
            'score': round(final_score, 3),
            'confidence': round(confidence, 2),
            'price_trend': price_analysis['trend'],
            'volume_signal': volume_analysis['signal'],
            'analysis_date': datetime.now().isoformat(),
            'data_points': {
                'price_score': round(price_score, 3),
                'volume_score': round(volume_score, 3),
                'green_candles': price_analysis.get('green_candles', 0),
                'total_candles': price_analysis.get('total_candles', 0),
                'volume_ratio': volume_analysis.get('volume_ratio', 1.0)
            }
        }
    
    def create_neutral_result(self, reason: str) -> dict:
        """Создание нейтрального результата"""
        return {
            'sentiment': 'NEUTRAL',
            'score': 0.0,
            'confidence': 0.1,
            'price_trend': 'unknown',
            'volume_signal': 'unknown',
            'analysis_date': datetime.now().isoformat(),
            'error_reason': reason,
            'data_points': {}
        }
    
    def get_market_sentiment(self) -> dict:
        """Общий рыночный настрой на основе ключевых тикеров"""
        key_tickers = ['SBER', 'GAZP', 'LKOH', 'ROSN', 'VTBR']
        
        results = []
        for ticker in key_tickers:
            try:
                result = self.analyze_ticker_sentiment(ticker, days_back=5)
                results.append(result)
            except Exception as e:
                self.logger.error(f"Ошибка анализа {ticker}: {e}")
        
        if results:
            avg_score = sum(r['score'] for r in results) / len(results)
            avg_confidence = sum(r['confidence'] for r in results) / len(results)
            
            if avg_score > 0.15:
                sentiment = 'POSITIVE'
            elif avg_score < -0.15:
                sentiment = 'NEGATIVE'
            else:
                sentiment = 'NEUTRAL'
            
            return {
                'sentiment': sentiment,
                'score': round(avg_score, 3),
                'confidence': round(avg_confidence, 2),
                'analyzed_tickers': len(results),
                'timestamp': datetime.now().isoformat()
            }
        else:
            return {
                'sentiment': 'NEUTRAL',
                'score': 0.0,
                'confidence': 0.0,
                'analyzed_tickers': 0,
                'timestamp': datetime.now().isoformat()
            }

def main():
    """Демонстрация работы с реальными данными"""
    token = os.getenv('TINKOFF_SANDBOX_TOKEN')
    
    if not token:
        print("❌ TINKOFF_SANDBOX_TOKEN не найден в .env файле")
        return
    
    analyzer = RealDataSentimentAnalyzer(token)
    
    print("🚀 SENTIMENT-АНАЛИЗ НА РЕАЛЬНЫХ ДАННЫХ TINKOFF API")
    print("=" * 60)
    
    # Тестируем ключевые тикеры
    test_tickers = ['SBER', 'GAZP', 'LKOH', 'YDEX']
    
    for ticker in test_tickers:
        print(f"\n🔍 Анализ {ticker}...")
        result = analyzer.analyze_ticker_sentiment(ticker)
        
        print(f"   Настроение: {result['sentiment']}")
        print(f"   Score: {result['score']:.3f}")
        print(f"   Confidence: {result['confidence']:.2f}")
        print(f"   Тренд цены: {result['price_trend']}")
        print(f"   Сигнал объема: {result['volume_signal']}")
        
        if 'data_points' in result and result['data_points']:
            data = result['data_points']
            print(f"   📊 Детали: {data.get('green_candles', 0)}/{data.get('total_candles', 0)} зелёных свечей")
    
    # Общий рыночный настрой
    print(f"\n🌐 ОБЩИЙ РЫНОЧНЫЙ НАСТРОЙ:")
    market = analyzer.get_market_sentiment()
    print(f"   Настроение: {market['sentiment']}")
    print(f"   Score: {market['score']:.3f}")
    print(f"   Confidence: {market['confidence']:.2f}")
    print(f"   Проанализировано тикеров: {market['analyzed_tickers']}")

if __name__ == '__main__':
    main()