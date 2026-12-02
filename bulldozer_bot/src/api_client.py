import ccxt
import json
import os
import time
import random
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
        # 마켓 정보 로드 (정밀도 및 호가 단위용)
        self.markets = self.exchange.load_markets()
        
        self.is_dry_run = self.config['trading'].get('is_dry_run', True)
        # 가상 자산 초기화 (1,000,000 KRW, 멀티 코인 관리용)
        self.virtual_balance = {
            'KRW': 1000000.0,
            'COINS': {}, # { 'BTC/KRW': 0.1, 'ETH/KRW': 1.0, ... }
            'INITIAL_KRW': 1000000.0
        }
        print(f"[INFO] Bithumb Client Initialized (Dry Run: {self.is_dry_run}, Balance: {self.virtual_balance['KRW']:,} KRW)")

    def get_market_info(self, symbol):
        return self.markets.get(symbol)

    def amount_to_precision(self, symbol, amount):
        return float(self.exchange.amount_to_precision(symbol, amount))

    def price_to_precision(self, symbol, price):
        return float(self.exchange.price_to_precision(symbol, price))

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

    def create_market_order(self, symbol, side, amount=None):
        """
        시장가 주문 (High-Fidelity Simulation)
        - 호가 훑기 (Walking the Book) 반영
        - 거래소 정밀도 준수
        - 네트워크 레이턴시 및 선점 실패(1% 확률) 시뮬레이션
        """
        if not self.is_dry_run:
            try:
                # 실제 주문 로직 (CCXT)
                order = self.exchange.create_market_order(symbol, side, amount)
                return order
            except Exception as e:
                print(f"[API ERR] Order failed: {e}")
                return None

        # --- Dry Run Logic ---
        
        # 1. 네트워크 레이턴시 시뮬레이션 (50ms ~ 200ms)
        time.sleep(random.uniform(0.05, 0.2))
        
        # 2. 선점 실패 시뮬레이션 (1% 확률로 이미 다른 봇이 물량을 가져감)
        if random.random() < 0.01:
            print(f"[DRY RUN] {symbol} {side.upper()} 선점 실패 (Preemption Failure)")
            return None

        # 3. 데이터 수집 (호가창 기반 체결가 산정)
        orderbook = self.get_order_book(symbol)
        if not orderbook: return None
        
        FEE_RATE = 0.0004 # 0.04%
        MIN_ORDER_KRW = 5000
        
        if side == "buy":
            # 매수 수량 결정 (잔액의 10%)
            buy_amount_krw = self.virtual_balance['KRW'] * 0.1
            if buy_amount_krw < MIN_ORDER_KRW:
                print(f"[SKIP] 잔액 부족 (Min: 5,000 KRW)")
                return None
            
            # 호가 훑기 (Walking the Book)
            remaining_krw = buy_amount_krw * (1 - FEE_RATE) # 수수료 제외한 금액으로 코인 매수
            total_coin_bought = 0
            weighted_price_sum = 0
            
            for price, qty in orderbook['asks']:
                if remaining_krw <= 0: break
                
                can_buy_qty = remaining_krw / price
                fill_qty = min(can_buy_qty, qty)
                
                total_coin_bought += fill_qty
                weighted_price_sum += fill_qty * price
                remaining_krw -= fill_qty * price
            
            if total_coin_bought == 0: return None
            
            exec_price = weighted_price_sum / total_coin_bought
            # 정밀도 적용
            exec_amount = self.amount_to_precision(symbol, total_coin_bought)
            
            self.virtual_balance['KRW'] -= buy_amount_krw
            self.virtual_balance['COINS'][symbol] = self.virtual_balance['COINS'].get(symbol, 0) + exec_amount
            
            print(f"[DRY RUN] BOUGHT {exec_amount:.6f} {symbol} at avg {exec_price:,.0f} KRW | Fee: {buy_amount_krw * FEE_RATE:,.1f} KRW")
            return {"status": "success", "price": exec_price, "amount": exec_amount}

        elif side == "sell":
            current_coin_qty = self.virtual_balance['COINS'].get(symbol, 0)
            if current_coin_qty <= 0: return None
            
            # 호가 훑기
            remaining_coin = current_coin_qty
            total_krw_gained = 0
            weighted_price_sum = 0
            
            for price, qty in orderbook['bids']:
                if remaining_coin <= 0: break
                
                fill_qty = min(remaining_coin, qty)
                total_krw_gained += fill_qty * price
                weighted_price_sum += fill_qty * price
                remaining_coin -= fill_qty * price
            
            if weighted_price_sum == 0: return None
            
            exec_price = weighted_price_sum / current_coin_qty
            fee = total_krw_gained * FEE_RATE
            net_proceeds = total_krw_gained - fee
            
            if total_krw_gained < MIN_ORDER_KRW:
                print(f"[SKIP] 최소 매도 금액 미달")
                return None
                
            self.virtual_balance['KRW'] += net_proceeds
            self.virtual_balance['COINS'][symbol] = 0
            
            print(f"[DRY RUN] SOLD {current_coin_qty:.6f} {symbol} at avg {exec_price:,.0f} KRW | Fee: {fee:,.1f} KRW")
            return {"status": "success", "price": exec_price, "amount": current_coin_qty}
            
        return None
