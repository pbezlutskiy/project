# modules/news_sources/tinkoff_news.py
"""
КЛИЕНТ ДЛЯ ПОЛУЧЕНИЯ НОВОСТЕЙ ИЗ TINKOFF INVEST API
"""

import logging
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from tinkoff.invest import Client, InstrumentIdType
from tinkoff.invest.services import Services
from tinkoff.invest.utils import now

class TinkoffNewsClient:
    """Клиент для работы с новостями Tinkoff API"""
    
    def __init__(self, token: str):
        self.token = token
        self.logger = logging.getLogger('TinkoffNewsClient')
        
    def fetch_news(self, ticker: str, days_back: int = 7) -> List[Dict]:
        """
        Получение новостей для тикера
        
        Args:
            ticker: Тикер акции (SBER, GAZP, etc)
            days_back: За сколько дней назад искать новости
            
        Returns:
            Список новостей
        """
        news_items = []
        
        try:
            with Client(self.token) as client:
                # Получаем FIGI по тикеру
                figi = self._get_figi_by_ticker(client, ticker)
                if not figi:
                    self.logger.warning(f"FIGI не найден для тикера {ticker}")
                    return []
                
                # Рассчитываем даты
                to_date = now()
                from_date = to_date - timedelta(days=days_back)
                
                # Получаем новости
                response = client.news.get_news_shell(
                    figi=figi,
                    from_=from_date,
                    to=to_date,
                    limit=50
                )
                
                # Обрабатываем новости
                for news_shell in response.news_shells:
                    news_item = self._parse_news_shell(news_shell)
                    if news_item:
                        news_items.append(news_item)
                        
                self.logger.info(f"Загружено {len(news_items)} новостей для {ticker}")
                
        except Exception as e:
            self.logger.error(f"Ошибка получения новостей для {ticker}: {e}")
            
        return news_items
    
    def _get_figi_by_ticker(self, client: Services, ticker: str) -> Optional[str]:
        """Получение FIGI по тикеру"""
        try:
            # Для российских акций
            response = client.instruments.find_instrument(query=ticker)
            
            for instrument in response.instruments:
                if instrument.ticker == ticker and instrument.class_code == 'TQBR':
                    return instrument.figi
                    
        except Exception as e:
            self.logger.error(f"Ошибка поиска FIGI для {ticker}: {e}")
            
        return None
    
    def _parse_news_shell(self, news_shell) -> Optional[Dict]:
        """Парсинг новости"""
        try:
            return {
                'id': news_shell.id,
                'title': getattr(news_shell, 'title', ''),
                'content': getattr(news_shell, 'content', ''),
                'source': getattr(news_shell, 'source', ''),
                'published_at': news_shell.published_at,
                'url': getattr(news_shell, 'url', '')
            }
        except Exception as e:
            self.logger.error(f"Ошибка парсинга новости: {e}")
            return None