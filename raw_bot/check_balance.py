import os
from dotenv import load_dotenv
import ccxt
import json

load_dotenv()

def check_real_balance():
    api_key = os.getenv('BITHUMB_API_KEY')
    secret_key = os.getenv('BITHUMB_SECRET_KEY')

    exchange = ccxt.bithumb({
        'apiKey': api_key,
        'secret': secret_key,
    })

    try:
        print("=== 빗썸 실제 잔고 조회 ===")
        balance = exchange.fetch_balance()
        
        # 보유 KRW
        krw = balance.get('KRW', {}).get('total', 0)
        print(f"보유 KRW: {krw:,.0f} KRW")
        
        # 보유 중인 코인 리스트 (0보다 큰 것만)
        print("\n보유 코인:")
        for coin, data in balance.items():
            if isinstance(data, dict) and data.get('total', 0) > 0 and coin != 'KRW' and coin != 'info' and coin != 'timestamp' and coin != 'datetime':
                print(f"- {coin}: {data['total']:.8f}")
                
        print("\nAPI 연결 성공!")
        
    except Exception as e:
        print(f"\n[ERROR] API 연결 실패: {e}")

if __name__ == "__main__":
    check_real_balance()
