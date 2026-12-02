import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import os
from datetime import datetime

def plot_trade_history():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(base_dir, "database/trading_bot.db")
    output_path = os.path.join(base_dir, "assets_trend_snapshot.png")
    
    print(f"=== Bithumb AI-Trader 거래 이력 기반 자산 추이 생성 ===")
    
    if not os.path.exists(db_path):
        print(f"[ERROR] 데이터베이스 파일이 없습니다: {db_path}")
        return

    try:
        with sqlite3.connect(db_path) as conn:
            # trade_history 테이블에서 최근 200개의 거래 이력과 당시 자산 가치 가져오기
            # reason 컬럼에 "Total: 1,000,000" 형태로 저장된 값을 파싱하여 자산 추이 추출
            query = """
                SELECT timestamp, reason 
                FROM trade_history 
                ORDER BY id DESC 
            """
            df = pd.read_sql_query(query, conn)
            
        if df.empty:
            print("[INFO] 아직 거래 이력이 없습니다. 봇이 매수/매도를 실행한 후 다시 시도해주세요.")
            return

        # 'Total: 1,000,000' 형태의 문자열에서 숫자만 추출하여 total_asset 컬럼 생성
        df['total_asset'] = df['reason'].str.extract(r'Total: ([\d,]+)')
        df['total_asset'] = df['total_asset'].str.replace(',', '').astype(float)
        
        # 시간 순서대로 정렬 (과거 -> 현재)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp')

        # 그래프 그리기
        plt.figure(figsize=(12, 7))
        plt.plot(df['timestamp'], df['total_asset'], marker='o', linestyle='-', color='#2c3e50', linewidth=2, markersize=5)
        
        # Y축 스케일 조정 (변화가 잘 보이게 줌인)
        current_min = df['total_asset'].min()
        current_max = df['total_asset'].max()
        padding = (current_max - current_min) * 0.15 if current_max != current_min else 5000
        
        # 최소 1% 변동폭은 보여주도록 패딩 확보
        if padding < 5000: padding = 5000
        plt.ylim(current_min - padding, current_max + padding)
        
        # 수익률 계산 (최초 거래 대비)
        initial_val = df['total_asset'].iloc[0]
        final_val = df['total_asset'].iloc[-1]
        profit_pct = (final_val - initial_val) / initial_val * 100
        
        plt.title(f"Asset Trend from Trade History (Profit: {profit_pct:+.2f}%)", fontsize=14)
        plt.xlabel("Trade Timestamp", fontsize=12)
        plt.ylabel("Asset Value (KRW)", fontsize=12)
        plt.grid(True, linestyle='--', alpha=0.6)
        plt.xticks(rotation=30)
        
        # 현재 자산 표시
        plt.annotate(f"Current: {final_val:,.0f} KRW", 
                     xy=(df['timestamp'].iloc[-1], final_val),
                     xytext=(10, 10), textcoords='offset points',
                     arrowprops=dict(arrowstyle='->', color='red'))

        plt.tight_layout()

        # 이미지로 저장 후 종료
        plt.savefig(output_path)
        print(f"\n[SUCCESS] 그래프가 성공적으로 저장되었습니다: {output_path}")
        print(f"최초 거래 자산: {initial_val:,.0f} KRW")
        print(f"최종 거래 자산: {final_val:,.0f} KRW (수익률: {profit_pct:+.2f}%)")

    except Exception as e:
        print(f"[ERROR] 그래프 생성 중 오류 발생: {e}")

if __name__ == "__main__":
    plot_trade_history()
