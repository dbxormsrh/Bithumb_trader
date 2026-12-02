import time
from datetime import datetime

class TraderLoop:
    def __init__(self, client, db, engine, model):
        self.client = client
        self.db = db
        self.engine = engine
        self.model = model
        # 설정에서 대상 코인 리스트 가져오기 (없으면 BTC 기본)
        self.symbols = client.config['trading'].get('target_coins', ["BTC/KRW"])
        self.running = True
        self.last_prices = {}

    def run_once(self):
        """멀티 코인 고속 매매 루프 (네트워크 및 API 안정성 강화)"""
        for symbol in self.symbols:
            try:
                # 1. 시세 및 호가창 조회
                ticker = self.client.get_ticker(symbol)
                # API Limit 보호를 위한 아주 짧은 휴식 (100 req/sec 한도 고려)
                time.sleep(0.01) 
                
                orderbook = self.client.get_order_book(symbol)
                time.sleep(0.01) 
                
                if not ticker or not orderbook:
                    print(f"[WARN] Failed to fetch data for {symbol}. Skipping...")
                    continue

                price = ticker['last']
                volume = ticker['baseVolume']
                self.last_prices[symbol] = price
                
                # 2. 분석 (호가 불균형)
                imbalance = self.engine.calculate_orderbook_imbalance(orderbook)
                
                # [로그] 현재 상태 출력 (매 루프마다 너무 많으면 줄여도 됨)
                # print(f"[STATUS] {symbol:<8} | Imbalance: {imbalance:.2f} | P: {price:,.0f}")

                market_data = {"current_price": price, "imbalance": imbalance}
                
                # 3. 모델 판단
                signal = self.model.predict(market_data)
                
                # 4. 실시간 자산 평가 및 기록
                krw = self.client.virtual_balance['KRW']
                # 평가 금액 계산 시 최신 시세 적용
                total_coin_val = 0
                for s in self.symbols:
                    s_qty = self.client.virtual_balance['COINS'].get(s, 0)
                    if s_qty > 0:
                        s_price = self.last_prices.get(s, price if s == symbol else 0)
                        total_coin_val += (s_qty * s_price)
                
                total_val = krw + total_coin_val
                self.db.log_balance(total_val, krw, total_coin_val)

                # 5. 주문 실행 (시그널 발생 시)
                if signal != "hold":
                    result = self.client.create_market_order(symbol, signal, 0)

                    if result:
                        self.db.log_trade(
                            symbol, signal, price, result['amount'], 
                            reason=f"Imbal: {imbalance:.2f} | Total: {total_val:,.0f}"
                        )
                        print(f"[{datetime.now().strftime('%H:%M:%S')}] \033[92m{symbol} {signal.upper()}\033[0m | P: {price:,.0f} | Bal: {total_val:,.0f}")

                # 시세 기록
                self.db.log_price(symbol, price, volume)

            except Exception as e:
                # 개별 종목 에러 시 기록 후 다음 종목 진행
                print(f"[RETRY] Symbol {symbol} Error: {e}")
                time.sleep(0.5)
                continue

    def start(self, interval=1):
        """메인 실행 루프"""
        print(f"[INFO] Original Bot HFT Loop Started for: {', '.join(self.symbols)}")
        try:
            while self.running:
                start_time = time.time()
                self.run_once()
                
                # 설정된 간격(interval)에서 실행 시간을 뺀 만큼만 휴식 (주기성 보장)
                elapsed = time.time() - start_time
                wait = max(0.1, interval - elapsed)
                time.sleep(wait)
                
        except KeyboardInterrupt:
            print("[INFO] Bot stopped by user.")
            self.running = False
            raise # Re-raise to stop the main loop as well
