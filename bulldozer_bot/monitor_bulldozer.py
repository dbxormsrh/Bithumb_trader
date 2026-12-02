import sqlite3
import os
import time
import pandas as pd
from datetime import datetime

def monitor():
    # 불도저 봇 전용 경로 설정
    base_dir = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(base_dir, "database/bulldozer.db")
    initial_krw = 1000000.0

    try:
        while True:
            # 화면 초기화
            os.system('clear' if os.name == 'posix' else 'cls')
            
            print(f" \033[91m[ BULLDOZER BOT MONITORING ]\033[0m ")
            print(f" 조 회 시 각 : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print("=" * 95)

            if os.path.exists(db_path):
                try:
                    with sqlite3.connect(db_path) as conn:
                        cursor = conn.cursor()
                        
                        # 1. 최신 자산 상태 (balance_history)
                        cursor.execute("SELECT total_asset_krw, krw_balance, coin_balance FROM balance_history ORDER BY id DESC LIMIT 1")
                        balance_row = cursor.fetchone()
                        
                        current_total = balance_row[0] if balance_row else initial_krw
                        current_krw = balance_row[1] if balance_row else initial_krw
                        current_coin_eval = balance_row[2] if balance_row else 0.0

                        # 2. 현재 거래 중인 종목들 자동 감지 (최근 1시간 내 데이터가 있는 종목)
                        cursor.execute("SELECT DISTINCT symbol FROM price_history WHERE timestamp > datetime('now', '-1 hour')")
                        active_symbols = [row[0] for row in cursor.fetchall()]
                        
                        if not active_symbols:
                            print("\n [WAIT] 활발하게 거래 중인 종목이 없습니다. 시세 데이터를 기다리는 중...")
                        else:
                            # 3. 종목별 상세 현황 (수량 계산)
                            inventory = {s: 0.0 for s in active_symbols}
                            cursor.execute("SELECT symbol, side, amount FROM trade_history")
                            for row in cursor.fetchall():
                                sym, side, amt = row
                                if sym in inventory:
                                    if side == 'buy': inventory[sym] += amt
                                    else: inventory[sym] -= amt

                            print(f" {'코인':<12} | {'보유수량':<12} | {'현재가':<12} | {'평가금액':<15} | {'상태'}")
                            print("-" * 95)
                            
                            calculated_coin_val = 0
                            for symbol in active_symbols:
                                # 최신 가격 및 지표(reason 필드 활용) 가져오기
                                cursor.execute("SELECT price FROM price_history WHERE symbol = ? ORDER BY id DESC LIMIT 1", (symbol,))
                                p_row = cursor.fetchone()
                                curr_price = p_row[0] if p_row else 0
                                
                                # 최신 거래 시의 사유(지표) 가져오기
                                cursor.execute("SELECT reason FROM trade_history WHERE symbol = ? ORDER BY id DESC LIMIT 1", (symbol,))
                                r_row = cursor.fetchone()
                                last_reason = r_row[0] if r_row else "N/A"
                                
                                qty = inventory.get(symbol, 0)
                                if qty < 1e-10: qty = 0 
                                
                                eval_val = qty * curr_price
                                calculated_coin_val += eval_val
                                
                                status_color = "\033[92mHOLDING\033[0m" if qty > 0 else "\033[90mWAITING\033[0m"
                                print(f" {symbol:<12} | {qty:<12.6f} | {curr_price:12,.0f} | {eval_val:15,.0f} KRW | {status_color}")
                                # print(f"   ㄴ Indicator: {last_reason}") # 지표 정보 추가 출력 시 주석 해제

                            # 4. 종합 요약
                            final_total = current_krw + calculated_coin_val
                            profit = final_total - initial_krw
                            profit_pct = (profit / initial_krw) * 100
                            
                            p_color = "\033[92m" if profit >= 0 else "\033[91m"
                            
                            print("-" * 95)
                            print(f" 보유 현금 : {current_krw:15,.0f} KRW")
                            print(f" 코인 평가 : {calculated_coin_val:15,.0f} KRW")
                            print(f" 총 자산   : {p_color}{final_total:15,.0f} KRW (수익률: {profit_pct:+.2f}%)\033[0m")
                        
                        # 5. 최근 불도저 공격(거래) 기록
                        print("\n \033[91m[ 최 근 거 래 (BULLDOZER ATTACK) ]\033[0m")
                        cursor.execute("SELECT timestamp, symbol, side, price, reason FROM trade_history ORDER BY id DESC LIMIT 5")
                        trades = cursor.fetchall()
                        for t in trades:
                            side_color = "\033[91mSELL\033[0m" if t[2] == "sell" else "\033[92mBUY \033[0m"
                            ts = t[0].split(' ')[1] if ' ' in t[0] else t[0]
                            print(f" {ts} | {t[1]:<10} | {side_color} | {t[3]:10,.0f} KRW | {t[4]}")

                except sqlite3.OperationalError as e:
                    print(f"\n [DB ERROR] {e} (봇이 DB를 생성 중일 수 있습니다)")
            else:
                print(f"\n [WAIT] DB 파일을 찾을 수 없습니다: {db_path}\n 봇을 먼저 실행해 주세요.")

            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n [INFO] 모니터링을 종료합니다.")

if __name__ == "__main__":
    monitor()
