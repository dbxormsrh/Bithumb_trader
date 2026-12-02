class BulldozerModel:
    def __init__(self, imbalance_threshold=0.25, tick_volume_threshold=2.0):
        self.imbalance_threshold = imbalance_threshold
        self.tick_volume_threshold = tick_volume_threshold
        print(f"[INFO] Bulldozer Model initialized (Imbalance: {self.imbalance_threshold}, Tick Vol: {self.tick_volume_threshold})")

    def predict(self, current_data):
        """
        호가 불균형 + 체결 강도(Tick Volume)를 결합하여 공격적으로 진입
        """
        if not current_data:
            return "hold"

        imbalance = current_data.get('imbalance', 0)
        # 최근 1초 체결량이 직전 10초 평균보다 얼마나 폭증했는지에 대한 지표 (가정)
        tick_volume_ratio = current_data.get('tick_volume_ratio', 1.0)
        
        # [매수 조건] 호가 불균형이 높고 + 체결량이 동반될 때 (Bulldozer Action)
        if imbalance > self.imbalance_threshold and tick_volume_ratio > self.tick_volume_threshold:
            return "buy"
        
        # [매도 조건] 호가 불균형이 낮아지거나 급격한 매도 체결 발생 시 즉시 탈출
        elif imbalance < -self.imbalance_threshold or tick_volume_ratio < (1 / self.tick_volume_threshold):
            return "sell"
            
        return "hold"
