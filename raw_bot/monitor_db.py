import sqlite3
import os
import time
import pandas as pd
from datetime import datetime

def monitor():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(base_dir, "database/trading_bot.db")
    
    symbols = ["BTC/KRW", "ETH/KRW", "XRP/KRW", "SOL/KRW", "DOGE/KRW"]
    initial_krw = 1000000.0

    try:
        while True:
            os.system('clear')
            print(f"=== Bithumb AI-Trader [실시간 모의투자 대시보드] ===")
            print(f"조회 시각: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print("-" * 65)

            if os.path.exists(db_path):
                with sqlite3.connect(db_path) as conn:
                    # 1. 봇이 직접 기록한 최신 상태(balance_history) 가져오기
                    cursor = conn.cursor()
                    cursor.execute("SELECT total_asset_krw, krw_balance, coin_balance FROM balance_history ORDER BY id DESC LIMIT 1")
                    balance_row = cursor.fetchone()
                    
                    current_total = balance_row[0] if balance_row else initial_krw
                    current_krw = balance_row[1] if balance_row else initial_krw
                    current_coin_eval = balance_row[2] if balance_row else 0.0

                    # 2. 개별 코인 수량 계산 (trade_history에서 정확히 합산)
                    inventory = {s: 0.0 for s in symbols}
                    cursor.execute("SELECT symbol, side, amount FROM trade_history")
                    for row in cursor.fetchall():
                        sym, side, amt = row
                        if sym in inventory:
                            if side == 'buy': inventory[sym] += amt
                            else: inventory[sym] -= amt
                    
                    # 3. 코인별 상세 정보 출력
                    print(f"{'코인':<8} | {'보유수량':<8} | {'현재가':<9} | {'평가금액':<15}")
                    print("-" * 65)
                    
                    calculated_coin_val = 0
                    for symbol in symbols:
                        cursor.execute("SELECT price FROM price_history WHERE symbol = ? ORDER BY id DESC LIMIT 1", (symbol,))
                        p_row = cursor.fetchone()
                        curr_price = p_row[0] if p_row else 0
                        
                        qty = inventory.get(symbol, 0)
                        if qty < 1e-10: qty = 0 # 아주 작은 부동소수점 오차 무시
                        
                        eval_val = qty * curr_price
                        calculated_coin_val += eval_val
                        
                        s_name = symbol.split('/')[0]
                        print(f"{s_name:<10} | {qty:<12.6f} | {curr_price:12,.0f} | {eval_val:15,.0f} KRW")

                    # 4. 종합 요약 (수치 일치 확인)
                    # 봇이 저장한 coin_balance와 여기서 계산한 calculated_coin_val이 다를 수 있으므로 계산치 우선
                    final_total = current_krw + calculated_coin_val
                    profit = final_total - initial_krw
                    profit_pct = (profit / initial_krw) * 100
                    
                    print("-" * 65)
                    print(f"보유 현금: {current_krw:15,.0f} KRW")
                    print(f"코인 평가: {calculated_coin_val:15,.0f} KRW")
                    print(f"총 자산  : {final_total:15,.0f} KRW (수익률: {profit_pct:+.2f}%)")
                    
                    # 5. 최근 5개 거래 이력
                    print("\n[최근 거래 이력]")
                    cursor.execute("SELECT timestamp, symbol, side, price FROM trade_history ORDER BY id DESC LIMIT 10")
                    trades = cursor.fetchall()
                    for t in trades:
                        color = "\033[91m" if t[2] == "sell" else "\033[92m"
                        print(f" {t[0].split(' ')[1]} | {t[1]:<8} | {color}{t[2].upper():<4}\033[0m | {t[3]:,.0f} KRW")
            else:
                print("\n[WAIT] 봇이 가동되어 데이터를 쌓을 때까지 기다려 주세요...")

            time.sleep(2)
            
    except KeyboardInterrupt:
        print("\n[INFO] 모니터링을 종료합니다.")

if __name__ == "__main__":
    monitor()
