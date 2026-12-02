import time
from datetime import datetime

class ClassicOrchestrator:
    def __init__(self, client, db, researcher, agents):
        self.client = client
        self.db = db
        self.researcher = researcher
        self.agents = agents
        self.symbols = client.config['trading']['target_coins']

    def run_investment_committee(self):
        """
        각 종목에 대해 투자 위원회 개최
        """
        for symbol in self.symbols:
            print(f"\n[COMMITTEE] Meeting started for {symbol} ({datetime.now().strftime('%Y-%m-%d %H:%M')})")
            
            # 1. 데이터 리서치 (Context)
            market_data = self.researcher.fetch_strategic_data(symbol)
            news_data = self.researcher.fetch_market_news(symbol)
            
            if not market_data: continue

            # 2. 각 전문가의 분석 보고서 작성 (Ollama 호출)
            print(" - Technical Analyst writing report...")
            tech_report = self.agents.technical_analyst(market_data)
            
            print(" - Sentiment Analyst writing report...")
            sent_report = self.agents.sentiment_analyst(news_data)
            
            print(" - Risk Manager assessing danger...")
            risk_report = self.agents.risk_manager(market_data, self.client.virtual_balance)

            # 3. 포트폴리오 매니저의 최종 결정
            reports = {
                "technical": tech_report,
                "sentiment": sent_report,
                "risk": risk_report
            }
            
            print(" - Portfolio Manager making final decision...")
            final_plan = self.agents.portfolio_manager(reports)
            
            self._execute_strategic_plan(symbol, final_plan, market_data)

    def _execute_strategic_plan(self, symbol, plan, data):
        """최종 결정에 따른 매매 실행 (수량 계산 로직 포함)"""
        decision = plan.get('decision', 'HOLD')
        reason = plan.get('reason', 'N/A')
        current_price = data['current_price']
        
        print(f"[{symbol}] Decision: {decision}")
        print(f"Reason: {reason}")
        
        if decision == 'BUY':
            # 1. 설정된 최대 포지션 금액과 현재 가용 잔고 중 작은 값을 선택
            max_size_krw = self.client.config['trading'].get('max_position_size_krw', 100000)
            available_krw = self.client.virtual_balance['KRW']
            
            # 실제 투자할 금액 (잔고의 90%까지만 사용하도록 안전장치)
            invest_krw = min(max_size_krw, available_krw * 0.9)
            
            if invest_krw > 1000: # 최소 주문 금액 체크
                amount = invest_krw / current_price
                result = self.client.create_market_order(symbol, 'buy', amount)
                if result:
                    # 실제 체결된 수량으로 기록
                    self.db.log_trade(symbol, 'buy', current_price, result['amount'], reason=f"PM: {reason}")
            else:
                print(f"[SKIP] 잔고 부족으로 매수 불가 ({invest_krw:.0f} KRW)")
                
        elif decision == 'SELL':
            # 보유 중인 코인 전량 매도
            current_coin_balance = self.client.virtual_balance['COINS'].get(symbol, 0)
            if current_coin_balance > 0:
                result = self.client.create_market_order(symbol, 'sell', current_coin_balance)
                if result:
                    self.db.log_trade(symbol, 'sell', current_price, result['amount'], reason=f"PM: {reason}")
            else:
                print(f"[SKIP] 보유 수량 없음 ({symbol})")

    def start(self, interval_hours=4):
        """
        클래식은 긴 호흡으로 동작 (기본 4시간마다 위원회 개최)
        """
        print(f"=== Classic Strategic Agent Started ===")
        print(f"Interval: Every {interval_hours} hours")
        
        while True:
            self.run_investment_committee()
            print(f"\n[SLEEP] Committee adjourned. Next meeting in {interval_hours} hours.")
            time.sleep(interval_hours * 3600)
