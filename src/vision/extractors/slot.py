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
        sg = config.slot_grid
        cg = config.slot_category_grid
        
        slot_data = []
        combined_slots_img = []
        
        bg1 = config.bg_ref_1_rgb
        bg2 = config.bg_ref_2_rgb
        
        for i in range(3):
            # 1. Capture Level Image
            lx = sg.x_start + i * (sg.slot_w + sg.gap)
            l_img = frame[max(0, sg.y_start):min(h, sg.y_start + sg.slot_h), 
                          max(0, lx):min(w, lx + sg.slot_w)]
            
            # 2. Capture Category Image
            cx = cg.x_start + i * (cg.slot_w + cg.gap)
            c_img = frame[max(0, cg.y_start):min(h, cg.y_start + cg.slot_h), 
                          max(0, cx):min(w, cx + cg.slot_w)]
            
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
