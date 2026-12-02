import sys
import os
import time
import traceback
from datetime import datetime

# src 폴더를 경로에 추가
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from api_client import BithumbClient
from db_manager import DBManager
from data_engine import DataEngine
from ai_model import FastHFTModel
from trader_loop import TraderLoop

def run_bot():
    """봇의 실행 환경을 초기화하고 루프를 시작합니다."""
    base_dir = os.path.dirname(os.path.abspath(__file__))
    config_file = os.path.join(base_dir, "config/config.json")
    
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] Initializing Bithumb HFT Scalper...")
    
    try:
        # 1. 각 모듈 초기화
        client = BithumbClient(config_file)
        db = DBManager()
        engine = DataEngine(db)
        # 기본 모델 (안정성을 위해 문턱값을 0.25로 약간 상향)
        model = FastHFTModel(imbalance_threshold=0.25)
        
        trader = TraderLoop(client, db, engine, model)
        
        # 2. 실시간 고속 루프 시작
        print("[INFO] Bot successfully initialized. Starting loop...")
        trader.start(interval=1)

    except Exception as e:
        print(f"[ERROR] Runtime Error: {e}")
        traceback.print_exc()
        raise e

def main():
    print("=== Bithumb Raw Bot [Self-Healing Mode] Starting ===")
    
    retry_count = 0
    db_path = "database/trading_bot.db" # 폴더 내 상대 경로 유지
    while True:
        try:
            run_bot()
        except KeyboardInterrupt:
            print("\n[INFO] Bot stopped by user. Exiting...")
            break
        except Exception as e:
            retry_count += 1
            wait_time = min(60, 2 ** retry_count) # 지수 백오프 (최대 60초)
            print(f"\n[CRITICAL] Bot crashed! Attempting restart #{retry_count} in {wait_time}s...")
            time.sleep(wait_time)
            
            # 재시작 전 환경 정리 (필요시)
            continue

if __name__ == "__main__":
    main()
