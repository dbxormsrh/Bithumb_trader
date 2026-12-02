import requests
import json
import re

class AgentTeam:
    def __init__(self, config):
        self.model = config['llm']['model']
        self.api_url = config['llm']['api_url']

    def _extract_json(self, text):
        """텍스트에서 JSON 블록만 추출하는 유틸리티"""
        try:
            # 1. 텍스트가 이미 순수 JSON인 경우
            return json.loads(text)
        except json.JSONDecodeError:
            # 2. 정규표현식으로 { ... } 블록 추출 시도
            match = re.search(r'\{.*\}', text, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group())
                except json.JSONDecodeError:
                    pass
            return None

    def _ask_llm(self, persona, task_description, context, default_response):
        prompt = f"""
        당신의 역할: {persona}
        수행할 작업: {task_description}
        
        [데이터 컨텍스트]
        {json.dumps(context, indent=2, ensure_ascii=False)}
        
        [지시 사항]
        - 전문적이고 냉철한 톤을 유지하세요.
        - 장기적(1~2주) 관점에서 분석하세요.
        - 반드시 아래 JSON 형식으로만 응답하세요.
        {json.dumps(default_response, indent=2, ensure_ascii=False)}
        """
        try:
            response = requests.post(self.api_url, json={
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "format": "json"
            }, timeout=30)
            
            raw_response = response.json().get('response', '')
            parsed_json = self._extract_json(raw_response)
            
            if parsed_json:
                return parsed_json
            return default_response
            
        except Exception as e:
            print(f"[LLM-ERR] Error calling Ollama: {e}")
            return default_response

    def technical_analyst(self, data):
        default = { "analysis": "Analysis failed", "sentiment_score": 0.0, "confidence": 0.0 }
        return self._ask_llm(
            "Senior Technical Analyst",
            "차트 지표(RSI, Trend, Volatility)를 바탕으로 기술적 지지/저항 및 추세를 분석하세요.",
            data,
            default
        )

    def sentiment_analyst(self, news):
        default = { "analysis": "Analysis failed", "sentiment_score": 0.0, "confidence": 0.0 }
        return self._ask_llm(
            "Macro Sentiment Specialist",
            "최근 뉴스 흐름과 거시 경제 맥락이 시장 심리에 미치는 영향을 분석하세요.",
            {"news": news},
            default
        )

    def risk_manager(self, data, portfolio):
        default = { "analysis": "Analysis failed", "sentiment_score": 0.0, "confidence": 0.0 }
        return self._ask_llm(
            "Chief Risk Officer",
            "현재가 대비 최근 저점을 기준으로 손절가를 산출하고, 기대 수익비(Risk/Reward)가 적절한지 판단하세요.",
            {"market": data, "portfolio": portfolio},
            default
        )

    def portfolio_manager(self, reports):
        default = { "decision": "HOLD", "reason": "Decision engine failed", "target_price": 0, "stop_loss": 0 }
        prompt = f"""
        당신은 투자 위원회의 최종 결정권자인 Portfolio Manager입니다.
        아래 전문가들의 보고서를 종합하여 최종 'BUY', 'SELL', 'HOLD' 중 하나를 결정하세요.
        
        [전문가 보고서]
        {json.dumps(reports, indent=2, ensure_ascii=False)}
        
        [지시 사항]
        - 신중한 장기 포지션 진입을 위해 모든 보고서가 긍정적일 때만 'BUY'를 고려하세요.
        - 장기적인 흐름(1~2주 이상)을 고려하세요.
        - 응답 형식:
        {json.dumps(default, indent=2, ensure_ascii=False)}
        """
        try:
            response = requests.post(self.api_url, json={
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "format": "json"
            }, timeout=30)
            
            raw_response = response.json().get('response', '')
            parsed_json = self._extract_json(raw_response)
            
            if parsed_json:
                return parsed_json
            return default
            
        except Exception as e:
            print(f"[LLM-ERR] Portfolio Manager error: {e}")
            return default
