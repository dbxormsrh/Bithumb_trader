import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
import os
from datetime import datetime

def compare_bots_performance():
    base_dir = "/home/aiia/gemini-cli/bithumb_trader"
    db_paths = {
        "Bulldozer": os.path.join(base_dir, "bulldozer_bot/database/bulldozer.db"),
        "Raw": os.path.join(base_dir, "raw_bot/database/trading_bot.db"),
        "Classic": os.path.join(base_dir, "classic_bot/database/classic.db")
    }
    
    output_path = os.path.join(base_dir, "bots_comparison.png")
    
    print(f"=== Bithumb Trading Bots Performance Comparison ===")
    
    plt.figure(figsize=(14, 8))
    initial_krw = 1000000.0

    for bot_name, db_path in db_paths.items():
        if not os.path.exists(db_path):
            print(f"[SKIP] {bot_name} database not found.")
            continue

        try:
            with sqlite3.connect(db_path) as conn:
                # balance_history 테이블에서 자산 추이 가져오기
                query = "SELECT timestamp, total_asset_krw FROM balance_history ORDER BY id ASC"
                df = pd.read_sql_query(query, conn)
                
            if df.empty:
                print(f"[SKIP] {bot_name} has no asset history.")
                continue

            # 데이터 전처리
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # 수익률(%) 계산 (초기 100만 원 대비)
            df['profit_pct'] = (df['total_asset_krw'] - initial_krw) / initial_krw * 100
            
            # 그래프에 추가
            plt.plot(df['timestamp'], df['profit_pct'], label=f"{bot_name} (Current: {df['profit_pct'].iloc[-1]:+.2f}%)", linewidth=2)
            
            print(f"[LOADED] {bot_name}: {len(df)} records found. Current Profit: {df['profit_pct'].iloc[-1]:+.2f}%")

        except Exception as e:
            print(f"[ERROR] Failed to process {bot_name}: {e}")

    plt.axhline(0, color='black', linestyle='--', alpha=0.5) # 원금 기준선
    plt.title("Bithumb Trading Bots: Profit (%) Comparison", fontsize=16)
    plt.xlabel("Time", fontsize=12)
    plt.ylabel("Profit / Loss (%)", fontsize=12)
    plt.legend()
    plt.grid(True, linestyle=':', alpha=0.6)
    plt.xticks(rotation=45)
    plt.tight_layout()

    # 이미지로 저장
    plt.savefig(output_path)
    print(f"\n[SUCCESS] Comparison graph saved to: {output_path}")

if __name__ == "__main__":
    compare_bots_performance()
