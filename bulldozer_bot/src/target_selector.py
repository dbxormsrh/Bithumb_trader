import ccxt
import pandas as pd

class TargetSelector:
    def __init__(self, exchange):
        self.exchange = exchange

    def select_top_volume_coins(self, limit=3):
        """
        빗썸에서 24시간 거래대금(quoteVolume)이 가장 높은 코인 리스트 반환
        """
        try:
            tickers = self.exchange.fetch_tickers()
            # KRW 마켓 종목만 필터링
            krw_tickers = {symbol: data for symbol, data in tickers.items() if symbol.endswith('/KRW')}
            
            # 거래대금(quoteVolume) 기준으로 정렬
            sorted_tickers = sorted(
                krw_tickers.items(), 
                key=lambda x: x[1].get('quoteVolume', 0) if x[1].get('quoteVolume') is not None else 0, 
                reverse=True
            )
            
            # 상위 N개 종목 추출
            top_coins = [symbol for symbol, data in sorted_tickers[:limit]]
            print(f"[INFO] Today's Bulldozer Targets (Volume): {top_coins}")
            return top_coins
            
        except Exception as e:
            print(f"[ERROR] Failed to select target coins: {e}")
            return ["BTC/KRW"] # 실패 시 기본값

    def select_top_volatility_coins(self, limit=3):
        """
        변동성(High-Low 비율)이 가장 큰 코인 리스트 반환
        """
        try:
            tickers = self.exchange.fetch_tickers()
            krw_tickers = {symbol: data for symbol, data in tickers.items() if symbol.endswith('/KRW')}
            
            # 변동성 계산: (High - Low) / Low
            volatility_list = []
            for symbol, data in krw_tickers.items():
                low = data.get('low', 0)
                high = data.get('high', 0)
                if low and low > 0:
                    vol = (high - low) / low
                    volatility_list.append((symbol, vol))
            
            sorted_vol = sorted(volatility_list, key=lambda x: x[1], reverse=True)
            top_vol_coins = [symbol for symbol, vol in sorted_vol[:limit]]
            print(f"[INFO] High Volatility Targets: {top_vol_coins}")
            return top_vol_coins
            
        except Exception as e:
            print(f"[ERROR] Failed to select volatility targets: {e}")
            return ["BTC/KRW"]
