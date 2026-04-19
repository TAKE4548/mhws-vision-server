import cv2
import base64
import re
import os
import sys

# Package level imports
from ..extractors.base import BaseExtractor
from ..image_processor import ImageProcessor

class RarityExtractor(BaseExtractor):
    """Extracts rarity information from the talisman UI."""
    
    def __init__(self, ocr_provider):
        self.ocr_provider = ocr_provider

    def extract(self, frame, config, **kwargs):
        h, w = frame.shape[:2]
        cfg_r = config.rarity
        r_y_s, r_y_e = cfg_r.y_start, cfg_r.y_end
        r_x_s, r_x_e = cfg_r.x_start, cfg_r.x_end
        if r_x_e == -1: 
            r_x_e = w
        
        rarity_crop = frame[min(r_y_s, h-1):min(r_y_e, h), min(r_x_s, w-1):min(r_x_e, w)]
        
        result = {"value": 0, "confidence": 0.0, "crop_b64": ""}
        
        if rarity_crop.size > 0:
            result["crop_b64"] = base64.b64encode(cv2.imencode('.png', rarity_crop)[1]).decode()
            processed_crop = ImageProcessor.preprocess_for_ocr(rarity_crop)
            ocr_res = self.ocr_provider.ocr_lv(processed_crop)
            
            if ocr_res and ocr_res[0]:
                rarity_text = " ".join([line[1][0] for line in ocr_res[0]])
                # Standardize common misreads
                rarity_text = rarity_text.replace('S', '5').replace('s', '5').replace('B', '8')
                m = re.search(r'RARE\s*(\d)', rarity_text, re.IGNORECASE)
                if m:
                    result["value"] = int(m.group(1))
                    # Safely get confidence from [[box, (text, conf)], ...] or [[box, text, conf], ...]
                    line = ocr_res[0][0]
                    if len(line) > 1 and isinstance(line[1], (list, tuple)) and len(line[1]) > 1:
                        result["confidence"] = float(line[1][1])
                    else:
                        result["confidence"] = 0.8 # Fallback
        
        return result
