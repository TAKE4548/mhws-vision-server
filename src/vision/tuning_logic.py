import numpy as np
from typing import List, Dict, Tuple

class TuningLogic:
    """
    Logic for analyzing recognition performance and optimizing confidence thresholds.
    """

    @staticmethod
    def calculate_metrics(results: List[Dict], labels: Dict[str, bool], threshold: float) -> Dict[str, float]:
        """
        Calculates precision, recall, and accuracy for a given threshold.
        """
        tp = 0  # True Positive: Score >= Threshold AND Label is Correct
        fp = 0  # False Positive: Score >= Threshold AND Label is Incorrect
        tn = 0  # True Negative: Score < Threshold AND Label is Incorrect
        fn = 0  # False Negative: Score < Threshold AND Label is Correct

        for res in results:
            cap_id = res.get("capture_id")
            if cap_id not in labels:
                continue
            
            is_correct = labels[cap_id]
            score = res.get("overall_confidence", 0.0)
            
            is_predicted_correct = (score >= threshold)
            
            if is_predicted_correct and is_correct:
                tp += 1
            elif is_predicted_correct and not is_correct:
                fp += 1
            elif not is_predicted_correct and not is_correct:
                tn += 1
            elif not is_predicted_correct and is_correct:
                fn += 1

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
        accuracy = (tp + tn) / (tp + tn + fp + fn) if (tp + tn + fp + fn) > 0 else 0.0

        return {
            "precision": precision,
            "recall": recall,
            "f1_score": f1_score,
            "accuracy": accuracy,
            "tp": tp, "fp": fp, "tn": tn, "fn": fn
        }

    @staticmethod
    def find_optimal_threshold(results: List[Dict], labels: Dict[str, bool]) -> Tuple[float, float]:
        """
        Iterates through thresholds to find the one that maximizes F1 score.
        Returns (optimal_threshold, max_f1).
        """
        if not labels:
            return 0.7, 0.0
            
        thresholds = np.linspace(0.0, 1.0, 101)
        best_threshold = 0.7
        max_f1 = -1.0
        
        for t in thresholds:
            m = TuningLogic.calculate_metrics(results, labels, t)
            if m["f1_score"] > max_f1:
                max_f1 = m["f1_score"]
                best_threshold = t
                
        return float(best_threshold), float(max_f1)

    @staticmethod
    def get_score_distribution(results: List[Dict], labels: Dict[str, bool]) -> Dict[str, List[float]]:
        """
        Returns scores grouped by their labels (Correct vs Incorrect).
        """
        dist = {"correct": [], "incorrect": []}
        for res in results:
            cap_id = res.get("capture_id")
            if cap_id in labels:
                score = res.get("overall_confidence", 0.0)
                if labels[cap_id]:
                    dist["correct"].append(score)
                else:
                    dist["incorrect"].append(score)
        return dist
