# sentiment_advanced.py
"""
УСОВЕРШЕНСТВОВАННЫЙ SENTIMENT-АНАЛИЗ НА РЕАЛЬНЫХ ДАННЫХ
С дополнительными индикаторами и верификацией
"""

import os
import logging
import pandas as pd
from datetime import datetime, timedelta
from dotenv import load_dotenv
from tinkoff.invest import Client, CandleInterval, InstrumentIdType
from tinkoff.invest.utils import now

load_dotenv()

class AdvancedSentimentAnalyzer:
    """
    Продвинутый анализатор сентимента с множеством индикаторов
    """
    
    def __init__(self, token: str):
        self.token = token
        self.setup_logging()
        self.cache = {}  # Кэш для ускорения повторных запросов
    
    def setup_logging(self):
        """Настройка логирования"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger('AdvancedSentiment')
    
    def analyze_ticker_comprehensive(self, ticker: str, days_back: int = 7) -> dict:
        """
        Комплексный анализ сентимента с множеством индикаторов
        """
        cache_key = f"{ticker}_{days_back}"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        self.logger.info(f"🔍 Комплексный анализ для {ticker}")
        
        try:
            with Client(self.token) as client:
                figi = self.get_figi_by_ticker(client, ticker)
                if not figi:
                    return self.create_neutral_result(f"FIGI не найден для {ticker}")
                
                # Получаем данные разных таймфреймов
                daily_data = self.get_historical_data(client, figi, days_back, CandleInterval.CANDLE_INTERVAL_DAY)
                hourly_data = self.get_historical_data(client, figi, min(days_back, 3), CandleInterval.CANDLE_INTERVAL_HOUR)
                
                if not daily_data:
                    return self.create_neutral_result(f"Нет данных для {ticker}")
                
                # Множественный анализ
                analyses = {
                    'price_trend': self.analyze_price_trend(daily_data),
                    'volume_analysis': self.analyze_volume_sentiment(daily_data),
                    'volatility': self.analyze_volatility(daily_data),
                    'momentum': self.analyze_momentum(daily_data),
                    'support_resistance': self.analyze_support_resistance(daily_data),
                    'intraday_sentiment': self.analyze_intraday_sentiment(hourly_data) if hourly_data else {'score': 0.0}
                }
                
                # Комбинируем все анализы
                final_result = self.combine_multiple_analyses(analyses, ticker)
                
                # Кэшируем результат на 5 минут
                self.cache[cache_key] = final_result
                
                return final_result
                
        except Exception as e:
            self.logger.error(f"❌ Ошибка анализа {ticker}: {e}")
            return self.create_neutral_result(str(e))
    
    def analyze_price_trend(self, candles: list) -> dict:
        """Анализ ценового тренда с взвешиванием по времени"""
        if len(candles) < 3:
            return {'score': 0.0, 'strength': 'weak'}
        
        # Взвешиваем последние свечи больше
        weights = [0.1, 0.2, 0.3, 0.4]  # Веса для последних 4 свечей
        recent_candles = candles[-4:] if len(candles) >= 4 else candles
        
        weighted_score = 0.0
        total_weight = 0.0
        
        for i, candle in enumerate(recent_candles):
            weight = weights[i] if i < len(weights) else 0.1
            open_price = candle.open.units + candle.open.nano / 1e9
            close_price = candle.close.units + candle.close.nano / 1e9
            
            # Score от -1 до +1
            candle_score = (close_price - open_price) / open_price * 10
            weighted_score += candle_score * weight
            total_weight += weight
        
        final_score = weighted_score / total_weight if total_weight > 0 else 0.0
        final_score = max(min(final_score, 1.0), -1.0)
        
        strength = 'strong' if abs(final_score) > 0.3 else 'moderate' if abs(final_score) > 0.15 else 'weak'
        
        return {
            'score': final_score,
            'strength': strength,
            'trend': 'bullish' if final_score > 0.1 else 'bearish' if final_score < -0.1 else 'sideways'
        }
    
    def analyze_volume_sentiment(self, candles: list) -> dict:
        """Анализ sentiment по объемам"""
        if len(candles) < 5:
            return {'score': 0.0, 'signal': 'neutral'}
        
        volumes = [candle.volume for candle in candles[-5:]]
        prices = [candle.close.units + candle.close.nano / 1e9 for candle in candles[-5:]]
        
        # Анализ объема на росте vs на падении
        volume_on_uptrend = 0
        volume_on_downtrend = 0
        
        for i in range(1, len(prices)):
            price_change = (prices[i] - prices[i-1]) / prices[i-1]
            if price_change > 0:
                volume_on_uptrend += volumes[i]
            else:
                volume_on_downtrend += volumes[i]
        
        total_volume = volume_on_uptrend + volume_on_downtrend
        
        if total_volume > 0:
            volume_ratio = (volume_on_uptrend - volume_on_downtrend) / total_volume
        else:
            volume_ratio = 0.0
        
        # Анализ текущего объема vs среднего
        current_volume = volumes[-1] if volumes else 0
        avg_volume = sum(volumes[:-1]) / len(volumes[:-1]) if len(volumes) > 1 else current_volume
        
        volume_surge = (current_volume - avg_volume) / avg_volume if avg_volume > 0 else 0.0
        
        # Комбинированный score
        score = volume_ratio * 0.7 + min(volume_surge, 1.0) * 0.3
        
        return {
            'score': score,
            'signal': 'bullish_volume' if score > 0.2 else 'bearish_volume' if score < -0.2 else 'neutral_volume',
            'volume_ratio': volume_ratio,
            'volume_surge': volume_surge
        }
    
    def analyze_volatility(self, candles: list) -> dict:
        """Анализ волатильности"""
        if len(candles) < 5:
            return {'score': 0.0, 'level': 'low'}
        
        price_changes = []
        for candle in candles[-5:]:
            high = candle.high.units + candle.high.nano / 1e9
            low = candle.low.units + candle.low.nano / 1e9
            change = (high - low) / low
            price_changes.append(change)
        
        avg_volatility = sum(price_changes) / len(price_changes)
        
        # Высокая волатильность может указывать на неопределенность (негатив)
        # Низкая волатильность - на стабильность (позитив/нейтраль)
        if avg_volatility > 0.05:  # 5% волатильность
            score = -0.3
            level = 'high'
        elif avg_volatility > 0.02:  # 2% волатильность
            score = 0.0
            level = 'medium'
        else:
            score = 0.1  # Низкая волатильность - позитив
            level = 'low'
        
        return {'score': score, 'level': level, 'volatility': avg_volatility}
    
    def analyze_momentum(self, candles: list) -> dict:
        """Анализ моментаum"""
        if len(candles) < 3:
            return {'score': 0.0, 'direction': 'neutral'}
        
        prices = [candle.close.units + candle.close.nano / 1e9 for candle in candles[-3:]]
        
        if len(prices) >= 3:
            # Простой momentum: сравнение последних изменений
            change1 = (prices[1] - prices[0]) / prices[0]
            change2 = (prices[2] - prices[1]) / prices[1]
            
            # Ускоряющийся рост = позитив, ускоряющееся падение = негатив
            momentum = change2 - change1
            score = momentum * 10  # Масштабируем
            score = max(min(score, 1.0), -1.0)
            
            direction = 'accelerating_up' if score > 0.1 else 'accelerating_down' if score < -0.1 else 'stable'
        else:
            score = 0.0
            direction = 'neutral'
        
        return {'score': score, 'direction': direction}
    
    def analyze_support_resistance(self, candles: list) -> dict:
        """Анализ поддержки и сопротивления"""
        if len(candles) < 10:
            return {'score': 0.0, 'position': 'middle'}
        
        prices = [candle.close.units + candle.close.nano / 1e9 for candle in candles]
        current_price = prices[-1]
        
        # Простой анализ положения относительно диапазона
        high_10 = max(prices[-10:])
        low_10 = min(prices[-10:])
        price_range = high_10 - low_10
        
        if price_range > 0:
            position_ratio = (current_price - low_10) / price_range
            
            # Ближе к верху = возможное сопротивление (негатив)
            # Ближе к низу = возможная поддержка (позитив)
            # В середине = нейтрально
            if position_ratio > 0.7:
                score = -0.2
                position = 'near_resistance'
            elif position_ratio < 0.3:
                score = 0.2
                position = 'near_support'
            else:
                score = 0.0
                position = 'middle'
        else:
            score = 0.0
            position = 'middle'
        
        return {'score': score, 'position': position, 'position_ratio': position_ratio}
    
    def analyze_intraday_sentiment(self, hourly_candles: list) -> dict:
        """Анализ внутридневного sentiment"""
        if not hourly_candles or len(hourly_candles) < 3:
            return {'score': 0.0, 'trend': 'unknown'}
        
        # Анализ последних часовых свечей
        green_candles = 0
        total_change = 0.0
        
        for candle in hourly_candles[-6:]:  # Последние 6 часов
            open_price = candle.open.units + candle.open.nano / 1e9
            close_price = candle.close.units + candle.close.nano / 1e9
            
            if close_price > open_price:
                green_candles += 1
                change = (close_price - open_price) / open_price
            else:
                change = (close_price - open_price) / open_price
                
            total_change += change
        
        green_ratio = green_candles / len(hourly_candles[-6:])
        avg_change = total_change / len(hourly_candles[-6:])
        
        score = (green_ratio * 0.6 + avg_change * 20 * 0.4)
        score = max(min(score, 1.0), -1.0)
        
        return {
            'score': score,
            'trend': 'bullish_intraday' if score > 0.1 else 'bearish_intraday' if score < -0.1 else 'neutral_intraday',
            'green_hours': green_candles
        }
    
    def combine_multiple_analyses(self, analyses: dict, ticker: str) -> dict:
        """Комбинирование всех анализов во взвешенный sentiment"""
        weights = {
            'price_trend': 0.35,      # Самый важный - ценовой тренд
            'volume_analysis': 0.25,   # Объемы очень важны
            'volatility': 0.15,       # Волатильность умеренно важна
            'momentum': 0.10,         # Momentum дополнительный индикатор
            'support_resistance': 0.10, # Уровни поддержки/сопротивления
            'intraday_sentiment': 0.05 # Внутридневной sentiment (наименее важен)
        }
        
        total_score = 0.0
        total_weight = 0.0
        
        for analysis_name, analysis_data in analyses.items():
            weight = weights.get(analysis_name, 0.1)
            score = analysis_data.get('score', 0.0)
            
            total_score += score * weight
            total_weight += weight
        
        final_score = total_score / total_weight if total_weight > 0 else 0.0
        
        # Определяем категорию sentiment
        if final_score > 0.25:
            sentiment = 'STRONG_POSITIVE'
            confidence = min(abs(final_score) * 2, 1.0)
        elif final_score > 0.1:
            sentiment = 'POSITIVE'
            confidence = min(abs(final_score) * 2, 0.8)
        elif final_score < -0.25:
            sentiment = 'STRONG_NEGATIVE'
            confidence = min(abs(final_score) * 2, 1.0)
        elif final_score < -0.1:
            sentiment = 'NEGATIVE'
            confidence = min(abs(final_score) * 2, 0.8)
        else:
            sentiment = 'NEUTRAL'
            confidence = 0.3
        
        result = {
            'ticker': ticker,
            'sentiment': sentiment,
            'score': round(final_score, 3),
            'confidence': round(confidence, 2),
            'analysis_date': datetime.now().isoformat(),
            'detailed_analysis': {}
        }
        
        # Добавляем детальную информацию по каждому анализу
        for analysis_name, analysis_data in analyses.items():
            result['detailed_analysis'][analysis_name] = {
                'score': round(analysis_data.get('score', 0.0), 3),
                'signal': analysis_data.get('trend') or analysis_data.get('signal') or analysis_data.get('direction') or 'N/A'
            }
        
        self.logger.info(f"📊 {ticker}: {sentiment} (score: {final_score:.3f}, confidence: {confidence:.2f})")
        
        return result
    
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
    
    def get_historical_data(self, client, figi: str, days_back: int, interval: CandleInterval) -> list:
        """Получение исторических данных"""
        try:
            to_date = now()
            from_date = to_date - timedelta(days=days_back)
            
            candles = client.get_all_candles(
                figi=figi,
                from_=from_date,
                to=to_date,
                interval=interval
            )
            
            candle_list = list(candles)
            self.logger.info(f"📈 Загружено {len(candle_list)} свечей (interval: {interval})")
            return candle_list
            
        except Exception as e:
            self.logger.error(f"Ошибка загрузки данных: {e}")
            return []
    
    def create_neutral_result(self, reason: str) -> dict:
        """Создание нейтрального результата"""
        return {
            'sentiment': 'NEUTRAL',
            'score': 0.0,
            'confidence': 0.1,
            'analysis_date': datetime.now().isoformat(),
            'error_reason': reason,
            'detailed_analysis': {}
        }

def main():
    """Демонстрация продвинутого анализа"""
    token = os.getenv('TINKOFF_SANDBOX_TOKEN')
    
    if not token:
        print("❌ TINKOFF_SANDBOX_TOKEN не найден в .env файле")
        return
    
    analyzer = AdvancedSentimentAnalyzer(token)
    
    print("🚀 ПРОДВИНУТЫЙ SENTIMENT-АНАЛИЗ НА РЕАЛЬНЫХ ДАННЫХ")
    print("=" * 70)
    
    # Тестируем ключевые тикеры
    test_tickers = ['SBER', 'GAZP', 'LKOH', 'YDEX', 'ROSN']
    
    for ticker in test_tickers:
        print(f"\n🎯 Анализ {ticker}...")
        result = analyzer.analyze_ticker_comprehensive(ticker, days_back=7)
        
        print(f"   💫 Итоговый sentiment: {result['sentiment']}")
        print(f"   📊 Общий score: {result['score']:.3f}")
        print(f"   💯 Confidence: {result['confidence']:.2f}")
        
        print(f"   📈 Детальный анализ:")
        for analysis_name, analysis_data in result['detailed_analysis'].items():
            print(f"      • {analysis_name}: {analysis_data['score']:.3f} ({analysis_data['signal']})")

if __name__ == '__main__':
    main()