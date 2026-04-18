import json
import os
from typing import List, Tuple, Optional

class MasterMatcher:
    """
    スキル名とレベルをマスタデータ(talisman_master.json)に基づいて補正するクラス。
    編集距離（Levenshtein距離）を使用して、最も近い正解スキル名に吸着させます。
    """
    def __init__(self, master_path: str = "src/data/talisman_master.json"):
        self.master_path = master_path
        self.skills = self._load_skills()

    def _load_skills(self) -> List[str]:
        if not os.path.exists(self.master_path):
            return []
        try:
            with open(self.master_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            all_skills = set()
            # groups内の全てのキーをスキル名として収集
            for group_id, skills in data.get('groups', {}).items():
                for skill_name in skills.keys():
                    all_skills.add(skill_name)
            
            return sorted(list(all_skills))
        except Exception:
            return []

    @staticmethod
    def levenshtein_distance(s1: str, s2: str) -> int:
        """2つの文字列の編集距離を計算する"""
        if len(s1) < len(s2):
            return MasterMatcher.levenshtein_distance(s2, s1)

        if len(s2) == 0:
            return len(s1)

        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row

        return previous_row[-1]

    def find_best_match(self, input_text: str, threshold: float = 0.4) -> Tuple[Optional[str], float, str]:
        """
        入力テキストに最も近いスキル名をマスタから検索する。
        返り値: (最良スキル名, スコア, マッチレベル['exact', 'fuzzy', 'none'])
        """
        if not self.skills or not input_text:
            return None, 0.0, "none"

        cleaned_input = input_text.strip().replace(" ", "").replace("　", "")
        if not cleaned_input:
            return None, 0.0, "none"

        best_skill = None
        max_score = -1.0
        
        # 優先的に吸着させる頻出スキルの定義
        PRIORITY_SKILLS = ["攻撃", "見切り", "弱点特効", "超会心", "匠", "回避性能", "回避距離UP"]

        for skill in self.skills:
            # 1. 完全一致
            if cleaned_input == skill:
                return skill, 1.0, "exact"

            # 2. 含有・被含有関係
            # マスタ側のスキル名が入力に含まれている、またはその逆
            if cleaned_input in skill or skill in cleaned_input:
                common_len = min(len(cleaned_input), len(skill))
                max_len = max(len(cleaned_input), len(skill))
                # 含有している場合は、文字数の割合に応じて 0.8以上のスコアを付与
                contain_score = 0.8 + (0.2 * (common_len / max_len))
                
                if contain_score > max_score:
                    max_score = contain_score
                    best_skill = skill
                continue

            # 3. 編集距離
            dist = self.levenshtein_distance(cleaned_input, skill)
            max_len = max(len(cleaned_input), len(skill))
            score = 1.0 - (dist / max_len) if max_len > 0 else 0.0

            if score > max_score:
                max_score = score
                best_skill = skill
            elif score == max_score and best_skill:
                # 同一スコアの場合、優先スキルを優先、または文字数が近い方を優先
                if skill in PRIORITY_SKILLS and best_skill not in PRIORITY_SKILLS:
                    best_skill = skill
                elif not (best_skill in PRIORITY_SKILLS and skill not in PRIORITY_SKILLS):
                    if abs(len(cleaned_input) - len(skill)) < abs(len(cleaned_input) - len(best_skill)):
                        best_skill = skill

        if max_score >= threshold:
            return best_skill, max_score, "fuzzy"
        else:
            return None, max_score, "none"

    def get_top_candidates(self, input_text: str, limit: int = 3, threshold: float = 0.4) -> List[dict]:
        """
        類似スコアが高い上位候補をリストで返す。
        """
        if not self.skills or not input_text:
            return []

        cleaned_input = input_text.strip().replace(" ", "").replace("　", "")
        results = []

        for skill in self.skills:
            dist = self.levenshtein_distance(cleaned_input, skill)
            max_len = max(len(cleaned_input), len(skill))
            score = 1.0 - (dist / max_len) if max_len > 0 else 0.0
            
            # 含有チェックによるボーナス
            if cleaned_input in skill or skill in cleaned_input:
                score = max(score, 0.8)

            if score >= threshold:
                results.append({"name": skill, "confidence": round(score, 3)})

        results.sort(key=lambda x: x["confidence"], reverse=True)
        return results[:limit]

if __name__ == "__main__":
    # テスト実行
    matcher = MasterMatcher(master_path="src/data/talisman_master.json")
    test_cases = ["回避距離", "回避性能UP", "匠", "攻激"]
    for test in test_cases:
        match, score = matcher.find_best_match(test)
        print(f"Input: {test} -> Match: {match} (Score: {score:.2f})")
