# modules/news_sources/moex_news.py
"""
КЛИЕНТ ДЛЯ ПОЛУЧЕНИЯ НОВОСТЕЙ С MOEX (БЕСПЛАТНО)
"""

import logging
import requests
from datetime import datetime, timedelta
from typing import List, Dict, Optional

class MoexNewsClient:
    """Клиент для новостей Московской биржи"""
    
    def __init__(self):
        self.logger = logging.getLogger('MoexNewsClient')
        self.base_url = "https://iss.moex.com/iss"
        
    def fetch_news(self, ticker: str, days_back: int = 7) -> List[Dict]:
        """
        Получение новостей с MOEX
        
        Args:
            ticker: Тикер акции
            days_back: За сколько дней назад искать
            
        Returns:
            Список новостей
        """
        news_items = []
        
        try:
            # MOEX ISS API для новостей
            url = f"{self.base_url}/news.csv"
            params = {
                'lang': 'ru',
                'limit': 100,
                'sort_order': 'desc'
            }
            
            response = requests.get(url, params=params)
            if response.status_code == 200:
                news_items = self._parse_moex_news(response.text, ticker, days_back)
                
            self.logger.info(f"MOEX: Загружено {len(news_items)} новостей для {ticker}")
            
        except Exception as e:
            self.logger.error(f"Ошибка получения новостей MOEX для {ticker}: {e}")
            
        return news_items
    
    def _parse_moex_news(self, csv_data: str, target_ticker: str, days_back: int) -> List[Dict]:
        """Парсинг CSV новостей MOEX"""
        news_items = []
        
        try:
            lines = csv_data.strip().split('\n')[1:]  # Пропускаем заголовок
            
            cutoff_date = datetime.now() - timedelta(days=days_back)
            
            for line in lines:
                parts = line.split(';')
                if len(parts) >= 4:
                    news_id = parts[0].strip('"')
                    title = parts[1].strip('"')
                    content = parts[2].strip('"')
                    published_str = parts[3].strip('"')
                    
                    # Парсим дату
                    try:
                        published_at = datetime.strptime(published_str, '%Y-%m-%d %H:%M:%S')
                    except:
                        continue
                    
                    # Фильтруем по дате
                    if published_at < cutoff_date:
                        continue
                    
                    # Проверяем упоминание тикера в заголовке или содержании
                    if (target_ticker.lower() in title.lower() or 
                        target_ticker.lower() in content.lower()):
                        
                        news_items.append({
                            'id': news_id,
                            'title': title,
                            'content': content,
                            'source': 'MOEX',
                            'published_at': published_at,
                            'url': f"https://iss.moex.com/iss/news/{news_id}"
                        })
                        
        except Exception as e:
            self.logger.error(f"Ошибка парсинга новостей MOEX: {e}")
            
        return news_items