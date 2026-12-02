class FastHFTModel:
    def __init__(self, imbalance_threshold=0.3):
        self.threshold = imbalance_threshold
        print(f"[INFO] HFT Model initialized (Threshold: {self.threshold})")

    def predict(self, current_data):
        """
        호가 불균형(Imbalance)을 바탕으로 즉각적인 매수/매도 신호 생성
        """
        if not current_data or 'imbalance' not in current_data:
            return "hold"

        imbalance = current_data['imbalance']
        
        # 매수 잔량이 매도 잔량보다 1.3배 이상 많으면 매수 시그널 (Imbalance > 0.3)
        if imbalance > self.threshold:
            return "buy"
        # 매도 잔량이 매수 잔량보다 1.3배 이상 많으면 매도 시그널 (Imbalance < -0.3)
        elif imbalance < -self.threshold:
            return "sell"
            
        return "hold"
