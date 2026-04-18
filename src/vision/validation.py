import json
import ollama

class ValidationService:
    """Handles validation of extraction results and consensus resolution between OCR and VLM."""
    
    def __init__(self, master_matcher, engine_config):
        self.master_matcher = master_matcher
        self.engine_config = engine_config

    def validate_result(self, results):
        """
        Validates the extracted data against master list and thresholds.
        Determines the review_status and validation flags.
        """
        # Skill status determination
        skill_status = "valid"
        if not results["extracted"]["skills"]:
            skill_status = "error"
        else:
            for sk in results["extracted"]["skills"]:
                if sk["confidence"] < 0.7: 
                    skill_status = "auto_corrected"
                if sk["confidence"] < 0.4: 
                    skill_status = "needs_selection"
                if sk["name"] == "Unknown": 
                    skill_status = "error"
        
        results["validation"]["skill"]["status"] = skill_status
        
        # Slot validation (MHWilds Specific)
        slots = results["extracted"].get("slots", [])
        rarity = results["extracted"].get("rarity", {}).get("value", 0)
        
        slot_status = "valid"
        slot_errors = []

        if not slots:
            slot_status = "error"
            slot_errors.append("No slots detected")
        else:
            # Rule 1: Rarity 8 Specifics
            if rarity == 8:
                # Slot 1 MUST be Weapon Lv1
                if slots[0]["type"] != "weapon" or slots[0]["level"] != 1:
                    slot_status = "error"
                    slot_errors.append("Rare 8 Slot 1 must be Weapon Lv1")
                
                # Slot 2 & 3 MUST be Armor Lv1 (if level > 0)
                for i in range(1, len(slots)):
                    if slots[i]["level"] > 0:
                        if slots[i]["type"] != "armor":
                            slot_status = "error"
                            slot_errors.append(f"Rare 8 Slot {i+1} must be Armor type")
                        if slots[i]["level"] > 1:
                            slot_status = "error"
                            slot_errors.append(f"Rare 8 Slot {i+1} must be Lv1")
            
            # Rule 2: Rarity <= 7 Specifics
            elif rarity <= 7:
                for i in range(len(slots)):
                    if slots[i]["level"] > 0:
                        if slots[i]["type"] != "armor":
                            slot_status = "error"
                            slot_errors.append(f"Rare {rarity} Slot {i+1} must be Armor type")

            # Rule 3: Descending Level Order [2, 1, 0] is OK, [1, 2, 0] is NG
            for i in range(len(slots) - 1):
                if slots[i]["level"] < slots[i+1]["level"]:
                    slot_status = "error"
                    slot_errors.append(f"Invalid slot order: Lv{slots[i]['level']} before Lv{slots[i+1]['level']}")

        results["validation"]["slot"]["status"] = slot_status
        results["validation"]["slot"]["errors"] = slot_errors
        results["validation"]["slot"]["original"] = [s["level"] for s in slots]
        results["validation"]["slot"]["corrected"] = results["validation"]["slot"]["original"]

        # Final penalty for unrecoverable errors
        if skill_status == "error" or slot_status == "error":
            results["overall_confidence"] = 0.0

        # Final review status check
        threshold = self.engine_config.ocr_confidence_threshold
        if results["overall_confidence"] >= threshold and results["validation"]["skill"]["status"] == "valid":
            results["review_status"] = "confirmed"

    def resolve_vlm_consensus(self, classical_data, vlm_raw_response, model_name):
        """
        Uses VLM to resolve ambiguities in OCR results by merging classical CV data 
        with VLM context.
        """
        decision_prompt = f"""
以下の解析結果を統合し、最終的な護石データ（JSON）を生成してください。

【入力データ】
- マスタ確定済みスキル: {json.dumps(classical_data.get("skills", []), ensure_ascii=False)}
- 補足OCRデータ: {json.dumps(classical_data.get("raw_debug", []), ensure_ascii=False)}
- VLM視点（非確定）: {vlm_raw_response}

【統合ルール】
1. **マスタ確定済みスキル**がある場合は、それを最優先で採用せよ。
2. その他のスキル・レベルについては、VLMの情報をマスタデータで正規化して採用せよ。
3. **スロット数・Lv**: 【Worker A の数値を絶対的正解】とせよ。
   入力スロットLv: {classical_data.get("slots")}
4. **スロット種別（武/防）**: VLMの情報を参照し、武器(weapon)か防具(armor)かを判定せよ。
   ※左側から順に割り当てろ。

【出力形式】
JSONのみ。keys: name, level, rarity, slots(list of {{"type": "armor"|"weapon", "level": N}}), skills(list of {{"name": str, "level": int}})
"""
        try:
            res = ollama.chat(
                model=model_name,
                messages=[{'role': 'user', 'content': decision_prompt}], 
                format='json',
                options={'keep_alive': 0}
            )
            result_json = json.loads(res['message']['content'])
            
            # Final validation: re-verify with master list
            final_skills = []
            ocr_skill_count = len(classical_data.get("skills", []))
            
            vlm_skills = result_json.get("skills", [])
            # Only keep at most ocr_skill_count if ocr found fewer than 3
            # (unless ocr found 0, which might be an error)
            limit = ocr_skill_count if ocr_skill_count > 0 else 3
            
            for i, sk in enumerate(vlm_skills):
                if i >= limit: break
                m_name, _ = self.master_matcher.find_best_match(sk["name"], threshold=0.7)
                if m_name: 
                    sk["name"] = m_name
                final_skills.append(sk)
            
            result_json["skills"] = final_skills
            return result_json
        except:
            return classical_data # Fallback to classical data on failure
