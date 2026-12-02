import pandas as pd
import numpy as np

class DataEngine:
    def __init__(self, db_manager):
        self.db = db_manager

    def calculate_indicators(self, prices):
        """기본적인 기술적 지표 계산 (RSI, MA 등)"""
        if len(prices) < 20:
            return None
        
        df = pd.DataFrame(prices, columns=['close'])
        
        # 1. 이동평균선 (Moving Average)
        df['ma5'] = df['close'].rolling(window=5).mean()
        df['ma20'] = df['close'].rolling(window=20).mean()
        
        # 2. RSI (Relative Strength Index)
        delta = df['close'].diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
        rs = gain / loss
        df['rsi'] = 100 - (100 / (1 + rs))
        
        return df.iloc[-1].to_dict()

    def calculate_orderbook_imbalance(self, orderbook):
        """
        호가 불균형(Imbalance) 계산
        매수 잔량과 매도 잔량의 비율을 통해 단기 방향성 예측
        """
        if not orderbook:
            return 0
            
        # 상위 5개 호가만 분석 (초단타용)
        bids = orderbook['bids'][:5]
        asks = orderbook['asks'][:5]
        
        total_bid_size = sum(bid[1] for bid in bids)
        total_ask_size = sum(ask[1] for ask in asks)
        
        # imbalance = (매수잔량 - 매도잔량) / (매수잔량 + 매도잔량)
        # 1에 가까울수록 매수세 강함, -1에 가까울수록 매도세 강함
        imbalance = (total_bid_size - total_ask_size) / (total_bid_size + total_ask_size)
        return imbalance

    def get_market_status(self, symbol):
        """DB 시세와 실시간 호가창을 결합하여 분석"""
        prices = self.db.get_recent_prices(symbol, limit=20)
        # (기존 로직 유지하며 호가창 분석 추가는 루프에서 수행)
        return prices
