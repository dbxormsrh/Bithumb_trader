import sqlite3
import os

def calculate_realistic_profit(bot_name, db_path):
    if not os.path.exists(db_path):
        return f"[SKIP] {bot_name} database not found."

    # 설정값
    INITIAL_BALANCE = 1000000.0
    FEE_RATE = 0.0004      # 0.04%
    SLIPPAGE_RATE = 0.0005 # 0.05%

    current_krw = INITIAL_BALANCE
    inventory = {} # { symbol: quantity }
    
    try:
        with sqlite3.connect(db_path) as conn:
            cursor = conn.cursor()
            # 거래 내역을 시간 순으로 정렬하여 가져옴
            cursor.execute("SELECT symbol, side, price, amount FROM trade_history ORDER BY id ASC")
            trades = cursor.fetchall()
            
            if not trades:
                return f"[INFO] {bot_name} has no trade history."

            for symbol, side, price, amount in trades:
                if side == 'buy':
                    # 매수: 슬리피지로 더 비싸게 사고 수수료 추가 발생
                    exec_price = price * (1 + SLIPPAGE_RATE)
                    cost_krw = amount * exec_price
                    fee = cost_krw * FEE_RATE
                    current_krw -= (cost_krw + fee)
                    inventory[symbol] = inventory.get(symbol, 0) + amount
                else:
                    # 매도: 슬리피지로 더 싸게 팔고 수수료 차감 후 입금
                    exec_price = price * (1 - SLIPPAGE_RATE)
                    revenue_krw = amount * exec_price
                    fee = revenue_krw * FEE_RATE
                    current_krw += (revenue_krw - fee)
                    inventory[symbol] = inventory.get(symbol, 0) - amount

            # 최종 평가액 계산 (마지막 시세 기준)
            total_coin_valuation = 0
            for symbol, qty in inventory.items():
                if qty > 0:
                    cursor.execute("SELECT price FROM price_history WHERE symbol = ? ORDER BY id DESC LIMIT 1", (symbol,))
                    row = cursor.fetchone()
                    last_price = row[0] if row else 0
                    total_coin_valuation += qty * last_price

            final_assets = current_krw + total_coin_valuation
            net_profit = final_assets - INITIAL_BALANCE
            profit_pct = (net_profit / INITIAL_BALANCE) * 100

            return {
                "bot": bot_name,
                "trades_count": len(trades),
                "final_krw": current_krw,
                "coin_valuation": total_coin_valuation,
                "total_assets": final_assets,
                "profit_pct": profit_pct
            }

    except Exception as e:
        return f"[ERROR] {bot_name}: {e}"

def main():
    base_dir = "/home/aiia/gemini-cli/bithumb_trader"
    bots = [
        ("Bulldozer", os.path.join(base_dir, "bulldozer_bot/database/bulldozer.db")),
        ("Raw", os.path.join(base_dir, "raw_bot/database/trading_bot.db"))
    ]

    print(f"{'Bot Name':<12} | {'Trades':<8} | {'Total Assets':<15} | {'Profit (%)':<10}")
    print("-" * 55)

    for name, path in bots:
        result = calculate_realistic_profit(name, path)
        if isinstance(result, dict):
            print(f"{result['bot']:<12} | {result['trades_count']:<8} | {result['total_assets']:>12,.0f} KRW | {result['profit_pct']:>+8.2f}%")
        else:
            print(result)

if __name__ == "__main__":
    main()
