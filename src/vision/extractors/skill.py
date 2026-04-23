import cv2
import base64
import re
import numpy as np
import os
import sys

# Package level imports
from ..extractors.base import BaseExtractor
from ..image_processor import ImageProcessor

class SkillExtractor(BaseExtractor):
    """Extracts skill names and levels from the talisman UI."""
    
    def __init__(self, ocr_provider, master_matcher):
        self.ocr_provider = ocr_provider
        self.master_matcher = master_matcher

    def extract(self, frame, config, **kwargs):
        h, w = frame.shape[:2]
        # Support both Pydantic model and SQLAlchemy model (dict-like)
        def _get(obj, key, default=0):
            if hasattr(obj, key): return getattr(obj, key)
            if isinstance(obj, dict): return obj.get(key, default)
            return getattr(obj, key, default)

        pw = config.parent_window
        px = _get(pw, "x")
        py = _get(pw, "y")
        
        skills_data = _get(config, "skills", [])
        skills = []
        
        for i, skill_roi in enumerate(skills_data):
            if i >= 3: break # Safety
            
            n_roi = _get(skill_roi, "name")
            l_roi = _get(skill_roi, "level")
            
            # Name crop coordinates
            n_x_s = px + _get(n_roi, "x_rel")
            n_y_s = py + _get(n_roi, "y_rel")
            n_x_e = n_x_s + _get(n_roi, "w")
            n_y_e = n_y_s + _get(n_roi, "h")
            
            # Level crop coordinates
            l_x_s = px + _get(l_roi, "x_rel")
            l_y_s = py + _get(l_roi, "y_rel")
            l_x_e = l_x_s + _get(l_roi, "w")
            l_y_e = l_y_s + _get(l_roi, "h")

            # Boundary checks
            n_x_s, n_y_s = max(0, n_x_s), max(0, n_y_s)
            n_x_e, n_y_e = min(w, n_x_e), min(h, n_y_e)
            l_x_s, l_y_s = max(0, l_x_s), max(0, l_y_s)
            l_x_e, l_y_e = min(w, l_x_e), min(h, l_y_e)

            name_crop = frame[n_y_s:n_y_e, n_x_s:n_x_e]
            lv_crop = frame[l_y_s:l_y_e, l_x_s:l_x_e]
            
            skill_info = {
                "name": "Unknown", "level": 0, "confidence": 0.0, 
                "raw_name": "", "raw_lv": "",
                "crop_b64": "", "lv_crop_b64": "",
                "candidates": []
            }
            
            if name_crop.size > 0:
                skill_info["crop_b64"] = base64.b64encode(cv2.imencode('.png', name_crop)[1]).decode()
            if lv_crop.size > 0:
                skill_info["lv_crop_b64"] = base64.b64encode(cv2.imencode('.png', lv_crop)[1]).decode()
            
            # Check if slot is empty (indicator detection)
            # Indicators (yellow squares) might be outside the narrow OCR crops
            # We check a wider region to be safe
            # Indicators detection
            # We use a combined region of name and level for indicator check
            row_y_s = min(n_y_s, l_y_s)
            row_y_e = max(n_y_e, l_y_e)
            row_x_s = min(n_x_s, l_x_s)
            row_x_e = max(n_x_e, l_x_e)
            row_crop = frame[row_y_s:row_y_e, row_x_s:row_x_e]
            
            if self._is_slot_empty(row_crop):
                continue

            # Initial OCR
            name_text, name_conf = self._ocr_name(name_crop)
            lv_text, lv_conf = self._ocr_lv(lv_crop)
            lvl = self._parse_level(lv_text)
            
            m_name, score, _ = self.master_matcher.find_best_match(name_text)
            
            skill_info.update({
                "name": m_name if m_name else name_text, 
                "raw_name": name_text,
                "raw_lv": lv_text,
                "level": lvl, 
                "confidence": round(score if m_name else name_conf, 3),
                "lv_confidence": round(lv_conf, 3),
                "candidates": self.master_matcher.get_top_candidates(name_text)
            })
            
            # TTA logic
            final_skill = self._apply_tta(name_crop, lv_crop, skill_info)
            if final_skill:
                # TTA might not have updated lv_confidence, ensure it's there
                if "lv_confidence" not in final_skill:
                    final_skill["lv_confidence"] = skill_info["lv_confidence"]
                skills.append(final_skill)
            else:
                skills.append(skill_info)
            
        return skills

    def _is_slot_empty(self, row_crop) -> bool:
        """
        Determines if a skill slot is empty based on several visual cues:
        1. Vibrant yellow skill level indicators (Hue 22-38)
        2. Clean white skill name text (Brightness > 230)
        """
        if row_crop is None or row_crop.size == 0:
            return True
            
        hsv = cv2.cvtColor(row_crop, cv2.COLOR_BGR2HSV)
        
        # 1. Detect vibrant yellow level indicators (Strict Hue to avoid brown noise)
        lower_vibrant = np.array([22, 100, 100])
        upper_vibrant = np.array([38, 255, 255])
        yellow_mask = cv2.inRange(hsv, lower_vibrant, upper_vibrant)
        yellow_pixels = cv2.countNonZero(yellow_mask)
        
        # 2. Detect very bright white skill name text (V > 230)
        lower_white = np.array([0, 0, 230])
        upper_white = np.array([180, 40, 255])
        white_mask = cv2.inRange(hsv, lower_white, upper_white)
        white_pixels = cv2.countNonZero(white_mask)
        
        # A slot is considered NOT empty if it has strong evidence of text OR indicators
        # Conservative thresholds: if ANY trace of indicator or text exists, it's NOT empty.
        # This prevents "False Negatives" where real skills disappear.
        has_indicator = yellow_pixels >= 10
        has_text = white_pixels >= 20
        
        if not has_indicator and not has_text:
            return True
            
        return False

    def _ocr_name(self, crop):
        if crop.size == 0: return "", 0.0
        ocr_res = self.ocr_provider.ocr_name(crop)
        if ocr_res and ocr_res[0]:
            texts = []
            confs = []
            for line in ocr_res[0]:
                if len(line) > 1:
                    # Case: [box, (text, conf)]
                    if isinstance(line[1], (list, tuple)) and len(line[1]) > 0:
                        texts.append(str(line[1][0]))
                        if len(line[1]) > 1:
                            confs.append(float(line[1][1]))
                        else:
                            confs.append(0.8)
                    # Case: [box, text, conf] (some versions)
                    elif isinstance(line[1], str):
                        texts.append(line[1])
                        if len(line) > 2:
                            confs.append(float(line[2]))
                        else:
                            confs.append(0.8)
            
            name_text = " ".join(texts)
            name_conf = np.mean(confs) if confs else 0.0
            return name_text, name_conf
        return "", 0.0

    def _ocr_lv(self, crop):
        if crop.size == 0: return "", 0.0
        processed = ImageProcessor.preprocess_for_ocr(crop)
        ocr_res = self.ocr_provider.ocr_lv(processed)
        if ocr_res and ocr_res[0]:
            texts = []
            confs = []
            for line in ocr_res[0]:
                if len(line) > 1:
                    if isinstance(line[1], (list, tuple)) and len(line[1]) > 0:
                        texts.append(str(line[1][0]))
                        if len(line[1]) > 1:
                            confs.append(float(line[1][1]))
                        else:
                            confs.append(0.8)
                    elif isinstance(line[1], str):
                        texts.append(line[1])
                        if len(line) > 2:
                            confs.append(float(line[2]))
                        else:
                            confs.append(0.8)
            
            lv_text = " ".join(texts)
            lv_conf = np.mean(confs) if confs else 0.0
            return lv_text, lv_conf
        return "", 0.0

    def _parse_level(self, lv_text):
        if not lv_text: return 0
        clean_lv = lv_text.replace('S', '5').replace('s', '5').replace('B', '8').replace('I', '1').replace('l', '1').replace('O', '0').replace('o', '0')
        m = re.search(r'(\d)', clean_lv)
        return int(m.group(1)) if m else 0

    def _apply_tta(self, name_crop, lv_crop, current_skill):
        tta_name_variations = ImageProcessor.generate_tta_variations(name_crop)
        tta_results = []
        for var_name, var_img in tta_name_variations:
            v_text, v_conf = self._ocr_name(var_img)
            if v_text:
                v_name, v_score, _ = self.master_matcher.find_best_match(v_text)
                tta_results.append({
                    "name": v_name if v_name else v_text,
                    "level": current_skill["level"],
                    "confidence": v_score if v_name else v_conf,
                    "raw_name": v_text,
                    "augmentation": var_name
                })
        
        final_tta = self._resolve_tta_consensus(tta_results)
        if final_tta:
            final_tta.update({
                "crop_b64": current_skill["crop_b64"],
                "lv_crop_b64": current_skill["lv_crop_b64"],
                "raw_lv": current_skill["raw_lv"],
                "candidates": self.master_matcher.get_top_candidates(final_tta["raw_name"]),
                "is_tta": True
            })
            return final_tta
        return None

    def _resolve_tta_consensus(self, tta_results):
        if not tta_results: return None
        votes = {}
        for res in tta_results:
            name = res.get("name")
            if not name: continue
            key = (name, res.get("level", 0))
            if key not in votes:
                votes[key] = {"count": 0, "max_conf": 0.0, "data": res}
            votes[key]["count"] += 1
            votes[key]["max_conf"] = max(votes[key]["max_conf"], res.get("confidence", 0.0))
            
        if not votes: return None
        sorted_votes = sorted(votes.items(), key=lambda x: (x[1]["count"], x[1]["max_conf"]), reverse=True)
        winner_info = sorted_votes[0][1]
        
        final_data = winner_info["data"].copy()
        boost = min(0.15, (winner_info["count"] - 1) * 0.05)
        final_data["confidence"] = min(1.0, round(winner_info["max_conf"] + boost, 3))
        final_data["tta_count"] = winner_info["count"]
        return final_data
