# ⚖️ Classic Bot: 지능형 전략 매매 에이전트

클래식은 **"신중한 분석으로 리스크를 최소화하고 추세를 먹는다"**는 컨셉의 전략가입니다.

## 🧠 멀티 에이전트 시스템 (Investment Committee)

Ollama(Llama3)를 통해 4명의 전문 에이전트가 협업하여 결정을 내립니다.

1.  **Technical Analyst**: 일봉/4시간봉 차트 지표(RSI, Trend) 분석.
2.  **Sentiment Analyst**: 실시간 뉴스 및 거시 경제 시황 분석.
3.  **Risk Manager**: 전저점 기준 손절가 산출 및 손익비(R/R) 계산.
4.  **Portfolio Manager (PM)**: 위 보고서를 종합하여 최종 **BUY/SELL/HOLD** 결정.

## 📈 매매 특징
- **긴 호흡:** 4시간 단위로 위원회를 개최하여 노이즈를 제거한 포지션 매매.
- **근거 있는 매매:** 모니터링 화면에서 PM이 내린 **논리적 사유**를 실시간 확인 가능.
- **로컬 AI:** 모든 데이터 분석은 로컬 Ollama에서 이루어져 보안과 비용 문제 해결.

## 🚀 실행 및 모니터링

```bash
# 봇 실행 (Ollama가 실행 중이어야 함)
python classic_main.py

# 실시간 모니터링 (새 터미널)
python monitor_classic.py
```
