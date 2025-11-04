import os
import re
import json
import logging
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Tuple, Optional

import requests
from tinkoff.invest import Client, CandleInterval
from tinkoff.invest.utils import now


class SentimentAnalyzer:
    """Модуль сентимент-анализа на основе новостей и рыночных данных.

    Источники новостей: NewsAPI (опционально по ключу), симуляция Telegram.
    Данные рынка: свечи Tinkoff API (часовые), минимум 50 шт.
    """

    def __init__(
        self,
        token: str,
        news_weight: float = 0.4,
        market_weight: float = 0.6,
        news_weight_no_news: float = 0.1,
        market_weight_no_news: float = 0.9,
        default_hours_back: int = 72,
        source_weights: Optional[Dict[str, float]] = None,
        recency_half_life_hours: float = 24.0,
    ) -> None:
        self.token = token
        self.logger = self._setup_logger()
        self.news_weight = news_weight
        self.market_weight = market_weight
        self.news_weight_no_news = news_weight_no_news
        self.market_weight_no_news = market_weight_no_news
        self.default_hours_back = default_hours_back
        self.source_weights = source_weights or {"NewsAPI": 1.0, "Telegram": 0.8}
        self.recency_half_life_hours = recency_half_life_hours
        self._load_keywords()

    def _setup_logger(self) -> logging.Logger:
        logger = logging.getLogger("SentimentAnalyzer")
        logger.setLevel(logging.INFO)
        if not logger.handlers:
            h = logging.StreamHandler()
            h.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
            logger.addHandler(h)
        return logger

    def _load_keywords(self) -> None:
        default_positive = [
            'рост','прибыль','увеличивает','покупка','рекомендуют','лидер','выше','сильный','успех',
            'доход','дивиденды','превышение','оптимизм','восстановление','прорыв','рекорд','улучшение',
            'укрепление','позитивный','выгода','преимущество','успешный','прогресс','уверенный','увеличился',
            'повышение','улучшился','достижение'
        ]
        default_negative = [
            'падение','убыток','снижает','продажа','опасения','слабый','ниже','сложности','проблемы',
            'ухудшение','обвал','коррекция','риски','неопределенность','просадка','дефицит','санкции',
            'негативный','потери','угрозы','кризис','снижение','опасный','снизился','ухудшился','проблема','риск'
        ]
        path = os.path.join(os.path.dirname(__file__), 'config', 'keywords.json')
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.positive_words = data.get('positive', default_positive)
            self.negative_words = data.get('negative', default_negative)
        except Exception:
            self.positive_words = default_positive
            self.negative_words = default_negative

    # ========= ПУБЛИЧНЫЕ АПИ =========
    def analyze_ticker(self, ticker: str, hours_back: Optional[int] = None) -> Dict:
        self.logger.info(f"🔍 Анализ сентимента для {ticker}")
        hours = hours_back if hours_back is not None else self.default_hours_back

        news_items: List[Dict] = []
        news_items.extend(self._get_newsapi_news(ticker, max(24, min(hours, 72))))
        news_items.extend(self._get_telegram_simulated(ticker, max(12, min(hours, 24))))
        news_items.sort(key=lambda x: self._normalize_dt(x['published_at']), reverse=True)

        news_sentiment = self._analyze_news(news_items)
        market_sentiment = self._analyze_market(ticker, hours)

        if news_sentiment['analyzed_news'] > 0:
            nw, mw = self.news_weight, self.market_weight
        else:
            nw, mw = self.news_weight_no_news, self.market_weight_no_news

        combined_score = news_sentiment['score'] * nw + market_sentiment.get('score', 0.0) * mw
        combined_confidence = news_sentiment['confidence'] * nw + market_sentiment.get('confidence', 0.5) * mw

        sentiment = (
            'POSITIVE' if combined_score > 0.2 else
            'SLIGHTLY_POSITIVE' if combined_score > 0.05 else
            'NEGATIVE' if combined_score < -0.2 else
            'SLIGHTLY_NEGATIVE' if combined_score < -0.05 else
            'NEUTRAL'
        )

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
                'sources': list(set([n['source'] for n in news_items]))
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
        return result

    def should_execute_trade(self, ticker: str, direction: str, hours_back: Optional[int] = None) -> Tuple[bool, str]:
        data = self.analyze_ticker(ticker, hours_back)
        dir_up = direction.upper()
        if dir_up == 'BUY' and data['sentiment'] in ('NEGATIVE', 'SLIGHTLY_NEGATIVE') and data['confidence'] >= 0.7:
            return False, f"Filtered BUY by sentiment {data['sentiment']} ({data['confidence']})"
        if dir_up == 'SELL' and data['sentiment'] in ('POSITIVE', 'SLIGHTLY_POSITIVE') and data['confidence'] >= 0.7:
            return False, f"Filtered SELL by sentiment {data['sentiment']} ({data['confidence']})"
        return True, "OK"

    # ========= НОВОСТИ =========
    def _get_newsapi_news(self, ticker: str, hours_back: int) -> List[Dict]:
        items: List[Dict] = []
        key = os.getenv('NEWSAPI_KEY')
        if not key:
            self.logger.info("📰 NewsAPI: ключ не задан, пропуск")
            return items
        company = self._company_name(ticker)
        if not company:
            return items
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours_back)
        for page in (1, 2):
            params = {
                'q': f"{company} OR {ticker}", 'language': 'ru', 'sortBy': 'publishedAt', 'pageSize': 20, 'page': page, 'apiKey': key
            }
            try:
                r = requests.get("https://newsapi.org/v2/everything", params=params, timeout=15)
                if r.status_code != 200:
                    break
                data = r.json()
                for a in data.get('articles', []):
                    try:
                        pub = datetime.fromisoformat(a.get('publishedAt', '').replace('Z', '+00:00'))
                    except Exception:
                        continue
                    pub = self._normalize_dt(pub)
                    if pub < cutoff:
                        continue
                    title = a.get('title', '')
                    content = a.get('description', '')
                    text = self._clean_text(f"{title} {content}")
                    if self._mentions_ticker(ticker, text):
                        items.append({
                            'source': a.get('source', {}).get('name', 'NewsAPI'),
                            'title': title,
                            'content': content,
                            'published_at': pub,
                            'url': a.get('url', ''),
                            'hashtags': self._extract_hashtags(text)
                        })
            except Exception as e:
                self.logger.warning(f"NewsAPI error: {e}")
                break
        self.logger.info(f"📰 NewsAPI: найдено {len(items)} новостей для {ticker}")
        return items

    def _get_telegram_simulated(self, ticker: str, hours_back: int) -> List[Dict]:
        import random
        items: List[Dict] = []
        company = self._company_name(ticker)
        hashtags = self._hashtags(ticker)
        templates = [
            (0.6, f"{company} показывает устойчивый рост {hashtags[0]}"),
            (0.3, f"Перспективы {company} оцениваются позитивно {hashtags[0]}"),
            (0.1, f"Новости по {ticker}: ожидание отчетности {hashtags[0]}"),
            (-0.2, f"Рыночные обсуждения по {company} {hashtags[0]}"),
            (-0.4, f"{company} сталкивается с вызовами {hashtags[0]}")
        ]
        channels = ['stocksi', 'mindnews', 'newssmartlab']
        max_messages = 3
        for i in range(min(max_messages, len(templates))):
            ch = random.choice(channels)
            score, text = templates[i]
            hours = random.randint(1, max(1, hours_back))
            items.append({
                'source': f'Telegram ({ch})',
                'title': f'{ticker} News',
                'content': text,
                'published_at': datetime.now(timezone.utc) - timedelta(hours=hours),
                'url': '',
                'hashtags': hashtags,
                'is_simulated': True,
                'sentiment_score': score
            })
        self.logger.info(f"📱 Telegram: найдено {len(items)} новостей для {ticker}")
        return items

    def _analyze_news(self, news_items: List[Dict]) -> Dict:
        if not news_items:
            return {'score': 0.0, 'confidence': 0.1, 'news_count': 0, 'analyzed_news': 0}
        # дедуп по нормализованному заголовку + источник
        seen, dedup = set(), []
        for n in news_items:
            key = (self._clean_text(n.get('title',''))[:120], n.get('source',''))
            if key in seen:
                continue
            seen.add(key)
            dedup.append(n)

        weighted_sum = 0.0
        weight_total = 0.0
        analyzed = 0
        for n in dedup:
            text = self._clean_text(f"{n.get('title','')} {n.get('content','')}")
            if n.get('is_simulated') and 'sentiment_score' in n:
                base = float(n['sentiment_score'])
            else:
                p = sum(1 for w in self.positive_words if w in text)
                ng = sum(1 for w in self.negative_words if w in text)
                tot = p + ng
                base = ((p - ng) / tot) if tot > 0 else 0.0
                base = max(min(base, 0.8), -0.8)
            src_w = self._source_weight(str(n.get('source','')))
            time_w = self._recency_decay(n.get('published_at'))
            w = max(0.05, src_w * time_w)
            weighted_sum += base * w
            weight_total += w
            analyzed += 1
        score = (weighted_sum / weight_total) if weight_total > 0 else 0.0
        confidence = min(weight_total / 3.0, 0.9)
        return {'score': score, 'confidence': confidence, 'news_count': len(news_items), 'analyzed_news': analyzed}

    # ========= РЫНОК =========
    def _analyze_market(self, ticker: str, hours_back: int) -> Dict:
        try:
            with Client(self.token) as client:
                figi = self._get_figi(client, ticker)
                if not figi:
                    return {'score': 0.0, 'confidence': 0.1, 'error': 'FIGI not found'}
                candles = self._get_candles_hourly(client, figi, hours_back)
                if not candles:
                    return {'score': 0.0, 'confidence': 0.1, 'error': 'No data'}
                price = self._price_trend(candles)
                volume = self._volume_sentiment(candles)
                score = price['score'] * 0.7 + volume['score'] * 0.3
                conf = max(price['confidence'], volume['confidence'])
                return {
                    'score': score,
                    'confidence': conf,
                    'price_trend': price['trend'],
                    'volume_signal': volume['signal'],
                    'data_points': len(candles)
                }
        except Exception as e:
            self.logger.error(f"Ошибка анализа рынка {ticker}: {e}")
            return {'score': 0.0, 'confidence': 0.1, 'error': str(e)}

    def _get_figi(self, client: Client, ticker: str) -> str:
        try:
            resp = client.instruments.find_instrument(query=ticker)
            for inst in resp.instruments:
                if getattr(inst, 'ticker', None) == ticker and getattr(inst, 'class_code', '') in ('TQBR','TQTF','TQTD'):
                    return inst.figi
        except Exception as e:
            self.logger.error(f"FIGI error {ticker}: {e}")
        return ""

    def _get_candles_hourly(self, client: Client, figi: str, hours_back: int) -> list:
        to_dt = now()
        needed = 50
        window_hours = max(hours_back, 72)
        attempts = 0
        result = []
        while attempts < 4:
            from_dt = to_dt - timedelta(hours=window_hours)
            data = client.get_all_candles(figi=figi, from_=from_dt, to=to_dt, interval=CandleInterval.CANDLE_INTERVAL_HOUR)
            result = list(data)
            if len(result) >= needed:
                break
            window_hours *= 2
            attempts += 1
        return result

    def _price_trend(self, candles: list) -> Dict:
        if len(candles) < 2:
            return {'score': 0.0, 'confidence': 0.1, 'trend': 'unknown'}
        recent = candles[-10:] if len(candles) >= 10 else candles
        green = 0
        total_change = 0.0
        for c in recent:
            op = c.open.units + c.open.nano / 1e9
            cl = c.close.units + c.close.nano / 1e9
            if cl > op:
                green += 1
            total_change += (cl - op) / max(op, 1e-9)
        ratio = green / len(recent)
        avg_ch = total_change / len(recent)
        score = max(min(ratio * 0.6 + avg_ch * 8 * 0.4, 1.0), -1.0)
        conf = min(len(recent) / 10.0, 1.0)
        trend = 'bullish' if score > 0.1 else 'bearish' if score < -0.1 else 'sideways'
        return {'score': score, 'confidence': conf, 'trend': trend}

    def _volume_sentiment(self, candles: list) -> Dict:
        if len(candles) < 3:
            return {'score': 0.0, 'confidence': 0.1, 'signal': 'unknown'}
        vols = [c.volume for c in candles[-3:]]
        recent_v = vols[-1]
        avg_v = sum(vols[:-1]) / max(len(vols[:-1]), 1)
        ratio = recent_v / avg_v if avg_v > 0 else 1.0
        if ratio > 1.5:
            s = 0.3
        elif ratio < 0.7:
            s = -0.2
        else:
            s = 0.0
        return {'score': s, 'confidence': 0.5, 'signal': 'high_volume' if ratio > 1.5 else 'low_volume' if ratio < 0.7 else 'normal'}

    # ========= УТИЛИТЫ =========
    def _normalize_dt(self, dt):
        if dt is None:
            return datetime.now(timezone.utc)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)

    def _clean_text(self, text: str) -> str:
        t = re.sub(r'https?://\S+', ' ', text or '')
        t = re.sub(r'#\w+', ' ', t)
        t = re.sub(r'\s+', ' ', t)
        return t.strip().lower()

    def _extract_hashtags(self, text: str) -> List[str]:
        return list(set(re.findall(r'#\w+', text or '')))

    def _company_name(self, ticker: str) -> str:
        mapping = {
            'SBER': 'Сбербанк', 'GAZP': 'Газпром', 'YDEX': 'Яндекс', 'YNDX': 'Яндекс', 'LKOH': 'Лукойл', 'ROSN': 'Роснефть', 'VTBR': 'ВТБ'
        }
        return mapping.get(ticker, ticker)

    def _hashtags(self, ticker: str) -> List[str]:
        return [f'#{ticker}']

    def _mentions_ticker(self, ticker: str, text: str) -> bool:
        tl = (text or '').lower()
        if ticker.lower() in tl:
            return True
        if self._company_name(ticker).lower() in tl:
            return True
        return False

    def _recency_decay(self, published_at: datetime) -> float:
        import math
        if not published_at:
            return 1.0
        hours = (datetime.now(timezone.utc) - self._normalize_dt(published_at)).total_seconds() / 3600.0
        lam = math.log(2) / float(max(0.1, self.recency_half_life_hours))
        return float(math.exp(-lam * max(0.0, hours)))

    def _source_weight(self, source_name: str) -> float:
        if not source_name:
            return 1.0
        if str(source_name).lower().startswith('telegram'):
            return self.source_weights.get('Telegram', 0.8)
        return self.source_weights.get(source_name, 1.0)


