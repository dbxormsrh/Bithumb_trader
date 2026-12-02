import sqlite3
import os
import time
from datetime import datetime

def monitor():
    # 클래식 봇 전용 경로 설정
    base_dir = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(base_dir, "database/classic.db")
    initial_krw = 1000000.0

    try:
        while True:
            os.system('clear' if os.name == 'posix' else 'cls')
            
            print(f" \033[94m[ CLASSIC STRATEGIC AGENT MONITORING ]\033[0m ")
            print(f" 조 회 시 각 : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            print("=" * 110)

            if os.path.exists(db_path):
                try:
                    with sqlite3.connect(db_path) as conn:
                        cursor = conn.cursor()
                        
                        # 1. 자산 현황
                        cursor.execute("SELECT total_asset_krw, krw_balance, coin_balance FROM balance_history ORDER BY id DESC LIMIT 1")
                        balance_row = cursor.fetchone()
                        
                        current_krw = balance_row[1] if balance_row else initial_krw
                        current_coin_eval = balance_row[2] if balance_row else 0.0
                        final_total = current_krw + current_coin_eval
                        profit_pct = ((final_total - initial_krw) / initial_krw) * 100

                        # 2. 현재 보유 중인 전략 포지션
                        print(f" [계좌 요약] 총 자산: {final_total:,.0f} KRW | 수익률: {profit_pct:+.2f}%")
                        print(f" [현금 잔고] {current_krw:,.0f} KRW | [평가 금액] {current_coin_eval:,.0f} KRW")
                        print("-" * 110)

                        # 3. 최근 투자 위원회 결정 이력 (Reason 포함)
                        print("\n \033[94m[ 최 근 투 자 위 원 회 결 정 (INVESTMENT COMMITTEE) ]\033[0m")
                        print(f" {'시간':<10} | {'종목':<10} | {'결정':<6} | {'가격':<12} | {'분석 근거'}")
                        print("-" * 110)
                        
                        cursor.execute("SELECT timestamp, symbol, side, price, reason FROM trade_history ORDER BY id DESC LIMIT 10")
                        trades = cursor.fetchall()
                        
                        if not trades:
                            print(" 아직 위원회 결정에 따른 매매 기록이 없습니다.")
                        else:
                            for t in trades:
                                color = "\033[92mBUY \033[0m" if t[2] == "buy" else "\033[91mSELL\033[0m"
                                ts = t[0].split(' ')[1] if ' ' in t[0] else t[0]
                                # 사유가 길 경우 일부만 표시
                                reason_summary = t[4][:70] + "..." if len(t[4]) > 70 else t[4]
                                print(f" {ts} | {t[1]:<10} | {color} | {t[3]:12,.0f} | {reason_summary}")

                except sqlite3.OperationalError:
                    print("\n [DB ERROR] 데이터베이스를 읽는 중 오류가 발생했습니다.")
            else:
                print(f"\n [WAIT] 클래식 봇을 실행하여 데이터를 생성해 주세요.\n 경로: {db_path}")

            time.sleep(10) # 클래식은 천천히 봐도 되므로 10초 간격 업데이트
            
    except KeyboardInterrupt:
        print("\n [INFO] 모니터링을 종료합니다.")

if __name__ == "__main__":
    monitor()
