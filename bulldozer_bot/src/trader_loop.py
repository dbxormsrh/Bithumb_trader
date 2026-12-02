import time
import asyncio
from datetime import datetime

class TraderLoop:
    def __init__(self, client, db, engine, model, symbols=None):
        self.client = client
        self.db = db
        self.engine = engine
        self.model = model
        self.symbols = symbols if symbols else client.config['trading'].get('target_coins', [])
        self.running = True
        self.last_prices = {}

    async def run_coin_strategy(self, symbol):
        """개별 종목별 독립적인 전략 실행 (Snapshot Integrity 검증 포함)"""
        try:
            # 1. 고정밀 데이터 수집 (시차 검증)
            t1 = time.time()
            ticker = self.client.get_ticker(symbol)
            t2 = time.time()
            orderbook = self.client.get_order_book(symbol)
            t3 = time.time()
            trades = self.client.fetch_trades(symbol, limit=20)
            t4 = time.time()
            
            # Snapshot Integrity 체크 (데이터 수집 간격이 500ms를 넘으면 폐기)
            total_latency = (t4 - t1) * 1000
            if total_latency > 500:
                print(f"[DISCARD] {symbol} 데이터 오염 감지 (Latency: {total_latency:.0f}ms > 500ms)")
                return

            if not ticker or not orderbook:
                return

            price = ticker['last']
            volume = ticker['baseVolume']
            self.last_prices[symbol] = price
            
            # 시세 기록
            self.db.log_price(symbol, price, volume)

            # 2. 분석
            imbalance = self.engine.calculate_orderbook_imbalance(orderbook)
            tick_volume_ratio = self.engine.calculate_tick_volume_ratio(trades)
            
            market_data = {
                "current_price": price, 
                "imbalance": imbalance,
                "tick_volume_ratio": tick_volume_ratio
            }
            
            # 3. 판단
            signal = self.model.predict(market_data)
            
            # 4. 실행
            if signal != "hold":
                # 자산 가치 계산 (비동기 루프 고려 시 lock이 필요할 수 있으나 시뮬레이션에선 단순화)
                result = self.client.create_market_order(symbol, signal)

                if result:
                    # 총 자산 기록을 위한 계산
                    krw = self.client.virtual_balance['KRW']
                    total_coin_val = sum(self.client.virtual_balance['COINS'].get(s, 0) * self.last_prices.get(s, 0) for s in self.symbols)
                    total_val = krw + total_coin_val
                    self.db.log_balance(total_val, krw, total_coin_val)
                    
                    self.db.log_trade(
                        symbol, signal, result['price'], result['amount'], 
                        reason=f"Imbal: {imbalance:.2f} | Latency: {total_latency:.0f}ms"
                    )
                    print(f"[{datetime.now().strftime('%H:%M:%S')}] {symbol} {signal.upper()} | P: {result['price']:,.0f} | Bal: {total_val:,.0f}")

        except Exception as e:
            print(f"[ERR] Error in {symbol} strategy: {e}")

    async def start_async(self, interval=1):
        """asyncio를 활용한 병렬 루프 실행"""
        print(f"[INFO] Starting Parallel Bulldozer HFT Loop for: {', '.join(self.symbols)}")
        while self.running:
            await self.run_once_async()
            await asyncio.sleep(interval)

    async def run_once_async(self):
        """모든 종목을 한 번에 병렬 처리"""
        tasks = [self.run_coin_strategy(symbol) for symbol in self.symbols]
        await asyncio.gather(*tasks)

    def run_once(self):
        """동기 방식 인터페이스 (main.py 호환)"""
        asyncio.run(self.run_once_async())

    def start(self, interval=1):
        """기존 동기 방식 인터페이스 유지 (main.py 호환용)"""
        try:
            asyncio.run(self.start_async(interval))
        except KeyboardInterrupt:
            print("[INFO] Bot stopped by user.")
            self.running = False
