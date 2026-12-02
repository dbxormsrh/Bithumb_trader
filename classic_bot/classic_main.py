import sys
import os
import time

# src 폴더를 경로에 추가
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from api_client import BithumbClient
from db_manager import DBManager
from researcher import StrategicResearcher
from agents import AgentTeam
from orchestrator import ClassicOrchestrator
from dotenv import load_dotenv

def main():
    print("=== Bithumb Classic Strategic Agent Starting ===")
    
    # 0. .env 로드 (부모 디렉토리의 .env 확인)
    base_dir = os.path.dirname(os.path.abspath(__file__))
    dotenv_path = os.path.join(os.path.dirname(base_dir), ".env")
    load_dotenv(dotenv_path)
    
    config_file = os.path.join(base_dir, "config/classic_config.json")
    db_path = "database/classic.db"

    try:
        # 1. 초기화
        client = BithumbClient(config_file)
        db = DBManager(db_path=db_path)
        researcher = StrategicResearcher(client)
        agents = AgentTeam(client.config)
        
        orchestrator = ClassicOrchestrator(client, db, researcher, agents)

    except Exception as e:
        print(f"[CRITICAL ERROR] Initialization failed: {e}")
        import traceback
        traceback.print_exc()
        return

    # 2. 전략 루프 시작 (장기 전략이므로 4시간 간격 권장)
    orchestrator.start(interval_hours=4)

if __name__ == "__main__":
    main()
