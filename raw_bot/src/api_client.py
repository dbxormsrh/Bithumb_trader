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
        # 가상 자산 및 시세 캐시 초기화
        self.virtual_balance = {
            'KRW': self.config['trading'].get('budget', 1000000.0),
            'COINS': {},
            'INITIAL_KRW': self.config['trading'].get('budget', 1000000.0)
        }
        self.last_prices = {}
        print(f"[INFO] Bithumb Client Initialized (Dry Run: {self.is_dry_run}, Budget: {self.virtual_balance['KRW']:,} KRW)")

    def get_ticker(self, symbol="BTC/KRW"):
        """현재 시세(Ticker) 정보 가져오기"""
        try:
            ticker = self.exchange.fetch_ticker(symbol)
            price = ticker['last']
            self.last_prices[symbol] = price
            print(f"[API RES] {symbol}: {price:,} KRW")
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

    def create_market_order(self, symbol, side, amount):
        """시장가 주문 (실제 거래 요소 반영: 수수료 0.04%, 슬리피지 0.05%, 최소 5,000원)"""
        if self.is_dry_run:
            # 실시간 가격 가져오기
            ticker = self.get_ticker(symbol)
            if not ticker: return None
            
            # 수수료 및 슬리피지 설정
            FEE_RATE = 0.0004      # 0.04%
            SLIPPAGE_RATE = 0.0005 # 0.05%
            MIN_ORDER_KRW = 5000   # 5,000 KRW
            
            raw_price = ticker['last']
            
            # 설정에서 최대 노출 비중 가져오기 (기본 30%)
            max_exposure_pct = self.config['trading'].get('max_exposure_pct', 0.3)

            if side == "buy":
                # 1. 자산 가치 및 비중 체크 (Slippage 미적용 가격 기준)
                current_krw = self.virtual_balance['KRW']
                total_coin_val = sum(qty * self.last_prices.get(sym, raw_price) for sym, qty in self.virtual_balance['COINS'].items())
                total_asset_val = current_krw + total_coin_val
                
                current_coin_val = self.virtual_balance['COINS'].get(symbol, 0) * raw_price
                if total_asset_val > 0 and (current_coin_val / total_asset_val) >= max_exposure_pct:
                    print(f"[SKIP] {symbol} 비중 초과 - 추가 매수 제한")
                    return None

                # 2. 매수 시: 슬리피지 적용 (더 비싸게 삼)
                exec_price = raw_price * (1 + SLIPPAGE_RATE)
                buy_amount_krw = self.virtual_balance['KRW'] * 0.1
                
                if buy_amount_krw < MIN_ORDER_KRW:
                    print(f"[SKIP] 최소 주문 금액 미달")
                    return None
                
                # 수수료 제외 실매수량
                net_buy_krw = buy_amount_krw * (1 - FEE_RATE)
                coin_to_buy = net_buy_krw / exec_price
                
                self.virtual_balance['KRW'] -= buy_amount_krw
                self.virtual_balance['COINS'][symbol] = self.virtual_balance['COINS'].get(symbol, 0) + coin_to_buy
                
                print(f"[DRY RUN] BOUGHT {coin_to_buy:.6f} {symbol} at {exec_price:,.0f} KRW | Fee: {buy_amount_krw * FEE_RATE:,.1f} KRW")
                return {"status": "success", "price": exec_price, "amount": coin_to_buy}
            
            elif side == "sell":
                # 매도 시: 슬리피지 적용 (더 싸게 팜)
                exec_price = raw_price * (1 - SLIPPAGE_RATE)
                current_coin_balance = self.virtual_balance['COINS'].get(symbol, 0)
                if current_coin_balance <= 0: return None
                
                sell_val_krw = current_coin_balance * exec_price
                if sell_val_krw < MIN_ORDER_KRW:
                    print(f"[SKIP] 최소 매도 금액 미달")
                    return None
                
                net_proceeds = sell_val_krw * (1 - FEE_RATE)
                self.virtual_balance['KRW'] += net_proceeds
                self.virtual_balance['COINS'][symbol] = 0
                
                print(f"[DRY RUN] SOLD {current_coin_balance:.6f} {symbol} at {exec_price:,.0f} KRW | Fee: {sell_val_krw * FEE_RATE:,.1f} KRW")
                return {"status": "success", "price": exec_price, "amount": current_coin_balance}
            
            return None
