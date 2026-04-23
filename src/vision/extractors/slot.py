import cv2
import base64
import numpy as np
import os
import sys

# Package level imports
from ..image_processor import ImageProcessor
from ..extractors.base import BaseExtractor

class SlotExtractor(BaseExtractor):
    """Extracts slot information using SlotDetector with grid-based logic."""
    
    def __init__(self, slot_detector):
        self.slot_detector = slot_detector

    def extract(self, frame, config, **kwargs):
        h, w = frame.shape[:2]
        # Support both Pydantic model and SQLAlchemy model (dict-like)
        def _get(obj, key, default=None):
            if hasattr(obj, key): return getattr(obj, key)
            if isinstance(obj, dict): return obj.get(key, default)
            return getattr(obj, key, default)

        pw = config.parent_window
        px, py = _get(pw, "x"), _get(pw, "y")
        
        # 1. Normalization (BG references)
        bg1, bg2 = [100, 100, 100], [50, 50, 50] # Fallbacks
        norm = _get(config, "normalization")
        if norm:
            bg_pt = _get(norm, "bg_point")
            fr_pt = _get(norm, "frame_point")
            if bg_pt:
                bx, by = px + _get(bg_pt, "x_rel"), py + _get(bg_pt, "y_rel")
                if 0 <= bx < w and 0 <= by < h: bg1 = frame[by, bx].tolist()
            if fr_pt:
                fx, fy = px + _get(fr_pt, "x_rel"), py + _get(fr_pt, "y_rel")
                if 0 <= fx < w and 0 <= fy < h: bg2 = frame[fy, fx].tolist()

        slot_data = []
        combined_slots_img = []
        
        slots_rois = _get(config, "slots", [])
        for i, slot_roi in enumerate(slots_rois):
            if i >= 3: break
            
            # Level ROI (Used for level detection)
            l_roi = _get(slot_roi, "level")
            lx_s, ly_s = px + _get(l_roi, "x_rel"), py + _get(l_roi, "y_rel")
            lw, lh = _get(l_roi, "w"), _get(l_roi, "h")
            
            # Category ROI (Used for weapon/armor detection)
            c_roi = _get(slot_roi, "icon")
            cx_s, cy_s = px + _get(c_roi, "x_rel"), py + _get(c_roi, "y_rel")
            cw, ch = _get(c_roi, "w"), _get(c_roi, "h")
            
            # Crops with boundary checks
            l_img = frame[max(0, ly_s):min(h, ly_s + lh), max(0, lx_s):min(w, lx_s + lw)]
            c_img = frame[max(0, cy_s):min(h, cy_s + ch), max(0, cx_s):min(w, cx_s + cw)]
            
            if l_img.size > 0:
                res = self.slot_detector.detect_slots(l_img, c_img, bg_refs=[bg1, bg2])
                if res:
                    slot_data.append(res[0])
                else:
                    slot_data.append({
                        "level": 0, "confidence": 1.0, "cat_confidence": 1.0,
                        "profile_b64": "", "type": "none"
                    })
                
                # Visual feedback: Horizontal stack for debug
                # Combine L and C vertically or side-by-side for the strip
                combined_unit = np.vstack([
                    cv2.resize(l_img, (28, 28)) if l_img.size > 0 else np.zeros((28,28,3), dtype=np.uint8),
                    cv2.resize(c_img, (28, 28)) if c_img.size > 0 else np.zeros((28,28,3), dtype=np.uint8)
                ])
                combined_slots_img.append(combined_unit)
            else:
                slot_data.append({
                    "level": 0, "confidence": 0.0, "cat_confidence": 0.0,
                    "profile_b64": "", "type": "none"
                })

        result = {
            "slots": slot_data,
            "crop_b64": ""
        }

        if combined_slots_img:
            debug_strip = np.hstack([
                cv2.copyMakeBorder(c, 0, 0, 0, 2, cv2.BORDER_CONSTANT, value=[50, 50, 50]) 
                for c in combined_slots_img
            ])
            result["crop_b64"] = base64.b64encode(cv2.imencode('.png', debug_strip)[1]).decode()
            
        return result
