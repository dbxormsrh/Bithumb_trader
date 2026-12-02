import pandas as pd
import numpy as np
from datetime import datetime

class StrategicResearcher:
    def __init__(self, client):
        self.client = client
        self.exchange = client.exchange

    def fetch_strategic_data(self, symbol):
        """
        4시간봉과 일봉 데이터를 가져와 기술적 맥락 요약
        """
        try:
            # 4시간봉 (최근 30개)
            ohlcv_4h = self.exchange.fetch_ohlcv(symbol, timeframe='4h', limit=30)
            df_4h = pd.DataFrame(ohlcv_4h, columns=['ts', 'open', 'high', 'low', 'close', 'vol'])
            
            # 일봉 (최근 14개)
            ohlcv_1d = self.exchange.fetch_ohlcv(symbol, timeframe='1d', limit=14)
            df_1d = pd.DataFrame(ohlcv_1d, columns=['ts', 'open', 'high', 'low', 'close', 'vol'])
            
            summary = {
                "symbol": symbol,
                "current_price": df_4h['close'].iloc[-1],
                "trend_4h": "Up" if df_4h['close'].iloc[-1] > df_4h['close'].mean() else "Down",
                "volatility_1d": (df_1d['high'].max() - df_1d['low'].min()) / df_1d['low'].min() * 100,
                "recent_high": df_1d['high'].max(),
                "recent_low": df_1d['low'].min(),
                "rsi": self._calculate_rsi(df_4h['close']),
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M")
            }
            return summary
        except Exception as e:
            print(f"[RE-ERR] Failed to fetch strategic data: {e}")
            return None

    def _calculate_rsi(self, series, period=14):
        delta = series.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs)).iloc[-1]

    def fetch_market_news(self, symbol):
        """
        실시간 뉴스 수집 (RSS Feed 활용)
        """
        import requests
        import xml.etree.ElementTree as ET
        
        news_list = []
        try:
            # CoinDesk RSS Feed (실제 운영 시 여러 소스 통합 가능)
            rss_url = "https://www.coindesk.com/arc/outboundfeeds/rss/"
            response = requests.get(rss_url, timeout=10)
            
            if response.status_code == 200:
                root = ET.fromstring(response.content)
                for item in root.findall('.//item')[:5]: # 최근 5개 뉴스
                    title = item.find('title').text
                    description = item.find('description').text if item.find('description') is not None else ""
                    news_list.append(f"{title}: {description[:100]}...")
            
            if not news_list:
                # 폴백 데이터
                news_list = [
                    "Bitcoin market shows steady growth amid institutional interest.",
                    f"Altcoin season might be approaching for {symbol}.",
                    "Global economic trends impact crypto asset volatility."
                ]
            return news_list
            
        except Exception as e:
            print(f"[RE-ERR] Failed to fetch news: {e}")
            return ["Global crypto market continues to evolve with high volatility."]
