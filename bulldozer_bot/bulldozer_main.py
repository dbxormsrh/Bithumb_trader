import sys
import os
import time
import argparse
from datetime import datetime

# src 폴더를 경로에 추가
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from api_client import BithumbClient
from db_manager import DBManager
from data_engine import DataEngine
from ai_model import BulldozerModel
from trader_loop import TraderLoop
from target_selector import TargetSelector

def get_current_date():
    """현재 날짜 반환 (YYYY-MM-DD)"""
    return datetime.now().strftime("%Y-%m-%d")

def main():
    parser = argparse.ArgumentParser(description="Bulldozer Aggressive Rotational Bot")
    parser.add_argument("--config", type=str, default="config/bulldozer_config.json", help="Path to config file")
    parser.add_argument("--db", type=str, default="database/bulldozer.db", help="Path to SQLite DB file")
    args = parser.parse_args()

    print(f"=== Bulldozer Bot Starting (Config: {args.config}, DB: {args.db}) ===", flush=True)
    
    base_dir = os.path.dirname(os.path.abspath(__file__))
    config_file = os.path.join(base_dir, args.config)
    
    try:
        # 1. 초기화
        print("[DEBUG] Initializing DB...", flush=True)
        db = DBManager(db_path=args.db)
        print("[DEBUG] Initializing Client (load_markets)...", flush=True)
        client = BithumbClient(config_file)
        print("[DEBUG] Initializing Engine...", flush=True)
        engine = DataEngine(db)
        print("[DEBUG] Initializing Model...", flush=True)
        model = BulldozerModel(imbalance_threshold=0.25, tick_volume_threshold=1.5)
        print("[DEBUG] Initializing Selector...", flush=True)
        selector = TargetSelector(client.exchange)
        
        print("[DEBUG] Initialization Complete.", flush=True)
        
        last_rotated_date = None
        trader = None

        while True:
            # 2. 날짜가 바뀌었는지 체크 (정각 기준 종목 교체)
            current_date = get_current_date()

            if last_rotated_date != current_date:
                print(f"\n[NEW DAY] Date changed to {current_date}. Selecting new Bulldozer targets...")
                new_targets = selector.select_top_volume_coins(limit=3)
                last_rotated_date = current_date
                
                # 새로운 종목으로 TraderLoop 생성
                trader = TraderLoop(client, db, engine, model, symbols=new_targets)
                print(f"[INFO] New Targets Assigned for {current_date}: {', '.join(new_targets)}")

            # 3. 고속 루프 실행
            if trader:
                trader.run_once()
            
            # API Limit 및 CPU 점유율 고려하여 0.5초 휴식
            time.sleep(0.5)

    except Exception as e:
        print(f"[CRITICAL ERROR] Bulldozer crashed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
