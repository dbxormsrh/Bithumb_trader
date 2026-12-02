import sqlite3
import os
from datetime import datetime

class DBManager:
    def __init__(self, db_path="database/trading_bot.db"):
        # 절대 경로로 변환
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.db_path = os.path.join(base_dir, db_path)
        self._init_db()

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def _init_db(self):
        """필요한 테이블 생성"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # 시세 기록 테이블
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS price_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    symbol TEXT,
                    price REAL,
                    volume REAL
                )
            ''')
            
            # 거래 내역 테이블
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS trade_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    symbol TEXT,
                    side TEXT, -- 'buy' or 'sell'
                    price REAL,
                    amount REAL,
                    total_krw REAL,
                    reason TEXT
                )
            ''')
            
            # 자산 상태 기록 테이블
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS balance_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    total_asset_krw REAL,
                    krw_balance REAL,
                    coin_balance REAL
                )
            ''')
            conn.commit()
            print(f"[INFO] Database initialized at {self.db_path}")

    def log_price(self, symbol, price, volume=0):
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO price_history (timestamp, symbol, price, volume) VALUES (?, ?, ?, ?)",
                (now, symbol, price, volume)
            )

    def log_trade(self, symbol, side, price, amount, reason=""):
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        total_krw = price * amount
        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO trade_history (timestamp, symbol, side, price, amount, total_krw, reason) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (now, symbol, side, price, amount, total_krw, reason)
            )

    def log_balance(self, total_asset_krw, krw_balance, coin_balance=0):
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO balance_history (timestamp, total_asset_krw, krw_balance, coin_balance) VALUES (?, ?, ?, ?)",
                (now, total_asset_krw, krw_balance, coin_balance)
            )

    def get_recent_prices(self, symbol, limit=100):
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT price FROM price_history WHERE symbol = ? ORDER BY timestamp DESC LIMIT ?",
                (symbol, limit)
            )
            return [row[0] for row in cursor.fetchall()][::-1]
