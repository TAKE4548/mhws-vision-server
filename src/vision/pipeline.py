import numpy as np
import os
import sys

# Package level imports
from vision.extractors.rarity import RarityExtractor
from vision.extractors.slot import SlotExtractor
from vision.extractors.skill import SkillExtractor
from vision.validation import ValidationService

class TalismanPipeline:
    """Orchestrates the talisman extraction process by coordinating multiple extractors."""
    
    def __init__(self, ocr_provider, slot_detector, master_matcher, engine_config):
        self.config = engine_config
        self.rarity_extractor = RarityExtractor(ocr_provider)
        self.slot_extractor = SlotExtractor(slot_detector)
        self.skill_extractor = SkillExtractor(ocr_provider, master_matcher)
        self.validation_service = ValidationService(master_matcher, engine_config)

    def process(self, frame, config):
        """Processes a single frame and returns a structured result."""
        if frame is None: 
            return None
        
        results = {
            "id": "talisman_" + str(np.random.randint(1000, 9999)),
            "extracted": {
                "rarity": {"value": 0, "confidence": 0.0},
                "skills": [],
                "slots": []
            },
            "overall_confidence": 1.0,
            "validation": {
                "skill": {"status": "error", "match_level": "none", "candidates": []},
                "slot": {"status": "error", "original": [], "corrected": []}
            },
            "review_status": "pending"
        }

        # 1. Extract components
        results["extracted"]["rarity"] = self.rarity_extractor.extract(frame, config)
        
        slot_res = self.slot_extractor.extract(frame, config)
        results["extracted"]["slots"] = slot_res["slots"]
        results["extracted"]["slots_crop_b64"] = slot_res["crop_b64"]
        
        results["extracted"]["skills"] = self.skill_extractor.extract(frame, config)

        # 2. Overall Confidence Calculation (Weighted Average)
        eco = config.engine
        weighted_sum = 0.0
        total_weight = 0.0
        
        # Rarity
        r_conf = results["extracted"]["rarity"].get("confidence", 0.0)
        weighted_sum += r_conf * eco.weight_rarity
        total_weight += eco.weight_rarity
        
        # Skills
        valid_skills = [
            s for s in results["extracted"]["skills"] 
            if s.get("name") and s.get("name") != "Unknown"
        ]
        for sk in valid_skills:
            # Skill Name (Weighted)
            weighted_sum += sk.get("confidence", 0.0) * eco.weight_skill_name
            total_weight += eco.weight_skill_name
            # Skill Level (Weighted)
            weighted_sum += sk.get("lv_confidence", 0.0) * eco.weight_skill_level
            total_weight += eco.weight_skill_level
            
        # Slots (Exclude level 0 / none if possible? No, slots are always 3 in UI grid)
        # But if total level is 0, they are "trustworthy" as empty.
        for sl in results["extracted"]["slots"]:
            # Slot Level (Weighted)
            weighted_sum += sl.get("confidence", 0.0) * eco.weight_slot_level
            total_weight += eco.weight_slot_level
            # Slot Category (Weighted)
            weighted_sum += sl.get("cat_confidence", 0.0) * eco.weight_slot_category
            total_weight += eco.weight_slot_category

        if total_weight > 0:
            results["overall_confidence"] = round(weighted_sum / total_weight, 3)

        # 3. Validation
        self.validation_service.validate_result(results)

        # 4. Final Safety Filter for empty skills
        # Removes skills that are still "Unknown" OR have empty names after all processing
        results["extracted"]["skills"] = [
            s for s in results["extracted"]["skills"] 
            if s.get("name") and s.get("name") != "Unknown"
        ]

        return results
