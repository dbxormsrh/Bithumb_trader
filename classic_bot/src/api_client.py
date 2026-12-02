import ccxt
import json
import os
from dotenv import load_dotenv

load_dotenv()

class BithumbClient:
    def __init__(self, config_path="config/config.json"):
        with open(config_path, "r") as f:
            self.config = json.load(f)
        
        # 환경 변수 우선 사용, 없으면 config.json 사용
        api_key = os.getenv('BITHUMB_API_KEY') or self.config.get('api_key')
        secret_key = os.getenv('BITHUMB_SECRET_KEY') or self.config.get('secret_key')

        self.exchange = ccxt.bithumb({
            'apiKey': api_key,
            'secret': secret_key,
            'enableRateLimit': True,
        })
        
        self.is_dry_run = self.config['trading'].get('is_dry_run', True)
        # 가상 자산 초기화 (1,000,000 KRW, 멀티 코인 관리용)
        self.virtual_balance = {
            'KRW': 1000000.0,
            'COINS': {}, # { 'BTC/KRW': 0.1, 'ETH/KRW': 1.0, ... }
            'INITIAL_KRW': 1000000.0
        }
        print(f"[INFO] Bithumb Client Initialized (Dry Run: {self.is_dry_run}, Balance: {self.virtual_balance['KRW']:,} KRW)")

    def get_ticker(self, symbol="BTC/KRW"):
        """현재 시세(Ticker) 정보 가져오기"""
        try:
            ticker = self.exchange.fetch_ticker(symbol)
            print(f"[API RES] {symbol}: {ticker['last']:,} KRW")
            return ticker
        except Exception as e:
            print(f"[API ERR] Ticker {symbol}: {e}")
            return None

    def get_balance(self):
        """계좌 잔고 조회 (KRW 및 주요 코인)"""
        try:
            balance = self.exchange.fetch_balance()
            print("[API RES] Balance fetched successfully")
            return balance
        except Exception as e:
            print(f"[API ERR] Balance: {e}")
            return None

    def get_order_book(self, symbol="BTC/KRW"):
        """호가창(Order Book) 정보 가져오기"""
        try:
            orderbook = self.exchange.fetch_order_book(symbol)
            print(f"[API RES] {symbol} OrderBook: {len(orderbook['bids'])} Bids, {len(orderbook['asks'])} Asks")
            return orderbook
        except Exception as e:
            print(f"[API ERR] OrderBook {symbol}: {e}")
            return None

    def fetch_trades(self, symbol="BTC/KRW", limit=20):
        """최근 체결 내역(Trades) 정보 가져오기"""
        try:
            trades = self.exchange.fetch_trades(symbol, limit=limit)
            return trades
        except Exception as e:
            print(f"[API ERR] FetchTrades {symbol}: {e}")
            return []

    def create_market_order(self, symbol, side, amount):
        """시장가 주문 (실제 거래 시 사용)"""
        if self.is_dry_run:
            # 실시간 가격 가져오기
            ticker = self.get_ticker(symbol)
            if not ticker: return None
            price = ticker['last']
            
            if side == "buy":
                # 매수: 전달받은 수량(amount)만큼 매수 시도
                cost_krw = amount * price
                if self.virtual_balance['KRW'] >= cost_krw:
                    self.virtual_balance['KRW'] -= cost_krw
                    self.virtual_balance['COINS'][symbol] = self.virtual_balance['COINS'].get(symbol, 0) + amount
                    print(f"[DRY RUN] BOUGHT {amount:.6f} {symbol} | 남은 KRW: {self.virtual_balance['KRW']:,.0f}")
                    return {"status": "success", "price": price, "amount": amount}
                else:
                    print(f"[SKIP] 잔액 부족으로 매수 불가 (필요: {cost_krw:,.0f} KRW)")
                    return None
            
            elif side == "sell":
                # 매도: 전달받은 수량(amount)만큼 매도 시도
                current_coin_balance = self.virtual_balance['COINS'].get(symbol, 0)
                if current_coin_balance >= amount:
                    gain_krw = amount * price
                    self.virtual_balance['KRW'] += gain_krw
                    self.virtual_balance['COINS'][symbol] -= amount
                    print(f"[DRY RUN] SOLD {amount:.6f} {symbol} | 현재 KRW: {self.virtual_balance['KRW']:,.0f}")
                    return {"status": "success", "price": price, "amount": amount}
                else:
                    print(f"[SKIP] 보유량 부족으로 매도 불가 (보유: {current_coin_balance:.6f})")
                    return None
            
            return None
