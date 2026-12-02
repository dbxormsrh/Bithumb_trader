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

    def calculate_tick_volume_ratio(self, trades):
        """
        최근 체결 강도(Tick Volume Ratio) 계산
        최근 5건의 평균 거래량이 그 이전 15건의 평균보다 얼마나 큰지 계산
        """
        if not trades or len(trades) < 10:
            return 1.0
        
        volumes = [t['amount'] for t in trades]
        recent_vol = np.mean(volumes[-5:])
        prev_vol = np.mean(volumes[:-5])
        
        if prev_vol == 0:
            return 1.0
            
        return recent_vol / prev_vol

    def calculate_weighted_avg_price(self, orderbook, side, amount):
        """
        호가창을 훑으며(Walking the book) 가중 평균 체결가 산출.
        side: 'buy' (asks 사용) or 'sell' (bids 사용)
        amount: 주문 수량 (코인 단위)
        """
        if not orderbook:
            return None
            
        orders = orderbook['asks'] if side == 'buy' else orderbook['bids']
        
        remaining_amount = amount
        total_cost = 0
        
        for price, qty in orders:
            if remaining_amount <= qty:
                total_cost += remaining_amount * price
                remaining_amount = 0
                break
            else:
                total_cost += qty * price
                remaining_amount -= qty
        
        # 만약 호가창 물량이 주문량보다 적으면 마지막 호가 가격으로 나머지 처리 (슬리피지 극대화 모사)
        if remaining_amount > 0:
            total_cost += remaining_amount * orders[-1][0]
            
        return total_cost / amount

    def get_market_status(self, symbol):
        """DB 시세와 실시간 호가창을 결합하여 분석"""
        prices = self.db.get_recent_prices(symbol, limit=20)
        # (기존 로직 유지하며 호가창 분석 추가는 루프에서 수행)
        return prices
