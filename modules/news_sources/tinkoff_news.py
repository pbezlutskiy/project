"""
Заготовка источника новостей Tinkoff (можно реализовать через публичные RSS/ленты брокера при наличии).
Пока используется NewsAPI и симуляция Telegram в основном анализаторе.
"""

class TinkoffNewsSource:
    def __init__(self):
        pass

    def fetch_news(self, ticker: str, hours_back: int = 24):
        return []


