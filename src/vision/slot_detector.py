import cv2
import numpy as np
import os
import base64

class SlotDetector:
    """
    Ultra-Stable Final Slot Detector.
    Uses 'Geometric Trapezoid Masking' + 'Single-Reference Baseline Subtraction'.
    Counts physical triangles while physics-masking the brown background frame.
    """
    def __init__(self, template_dir=None):
        self.log_path = "slot_recognition_trace.log"
        self.debug_dir = "scratch"
        self.template_dir = template_dir
        os.makedirs(self.debug_dir, exist_ok=True)
        
        # Load sub-icon templates
        self.weapon_template = None
        self.armor_template = None
        if template_dir:
            w_path = os.path.join(template_dir, "weapon_subicon.png")
            a_path = os.path.join(template_dir, "armor_subicon.png")
            if os.path.exists(w_path): self.weapon_template = cv2.imread(w_path)
            if os.path.exists(a_path): self.armor_template = cv2.imread(a_path)

        with open(self.log_path, "w", encoding="utf-8") as f:
            f.write(f"--- SlotDetector SIMPLIFIED GEOMETRIC MODE Initialized ---\n")

    def detect_slots(self, level_img, category_img, bg_refs=None):
        if level_img is None or level_img.size == 0:
            return [{"level": 0, "confidence": 0.0, "profile_b64": "", "type": "none"}]
            
        if bg_refs is None:
            # Fallback (mostly for safety)
            bg_refs = [[100, 100, 100], [50, 50, 50]]
            
            
        img = level_img.astype(float)
        h, w = img.shape[:2]
        
        # 1. Create a Tight Trapezoid Mask to exclude background color noise
        mask = np.zeros((h, w), dtype=np.float32)
        pts = np.array([
            [int(w * 0.25), 0],         
            [int(w * 0.75), 0],         
            [w, h],                     
            [0, h]                      
        ], np.int32)
        cv2.fillPoly(mask, [pts], 1.0)
        
        # 2. Focus on the core triangle area
        y_s_crop, y_e_crop = int(h * 0.1), int(h * 0.9) 
        img_center = img[y_s_crop:y_e_crop, :]
        mask_center = mask[y_s_crop:y_e_crop, :]
        
        # 3. Single-Reference Saliency: Only Gray Socket (Ref 1)
        ref1 = np.array(bg_refs[0])
        dist1 = np.sqrt(np.sum((img_center - ref1)**2, axis=2))
        
        # Saliency: Apply the tight geometric mask
        saliency_map = dist1 * mask_center
        
        # 4. Horizontal Profile: Use MASK-SUM normalized projection
        # This prevents edge tapering at the sides of the trapezoid mask
        mask_sum = np.sum(mask_center, axis=0)
        raw_profile = np.sum(saliency_map, axis=0) / np.maximum(1, mask_sum)
        
        # 5. Baseline Correction: Subtract the noise floor within the valid mask
        valid_indices = np.where(mask_sum > 0.5 * np.max(mask_sum))[0]
        if len(valid_indices) > 0:
            v_min = np.min(raw_profile[valid_indices])
            raw_profile = np.maximum(0, raw_profile - v_min)
        
        # 6. Light Smoothing to stabilize jitter
        kernel = np.ones(3) / 3.0
        profile = np.convolve(raw_profile, kernel, mode='same')
        
        p_max = np.max(profile)
        p_mean = np.mean(profile[valid_indices]) if len(valid_indices) > 0 else 0
        
        # 7. Peak Detection Logic
        peaks = []
        # Absolute noise floor (30.0) balanced for noise vs sensitivity
        threshold = max(30.0, p_max * 0.60) 
        
        # Plateau Detection: Extra guard for flat empty slots
        is_plateau = (p_mean > 20.0 and (p_mean / max(1.0, p_max)) > 0.85)
        
        if not is_plateau:
            for i in range(1, w - 1):
                # Strict peak comparison
                if profile[i] >= profile[i-1] and profile[i] >= profile[i+1]:
                    if profile[i] > threshold:
                        if profile[i] > profile[i-1] or profile[i] > profile[i+1]:
                            peaks.append(i)
        
        # 8. Mountain Fusion: Set to 5px to dead-sure separating Lv3 dots
        final_peaks = []
        if peaks:
            final_peaks.append(peaks[0])
            for p in peaks[1:]:
                # Triangles at 1440p Lv3 can be as close as 5-6px center-to-center
                if p - final_peaks[-1] >= 5: 
                    final_peaks.append(p)
                    
        level = len(final_peaks)
        if level > 3: level = 3
        
        # 8.5 Conditional Ref2 Check (User Proposed Logic)
        # Calculate Background Reference (Ref2) Distance ALWAYS for debug/none filtering
        ref2 = np.array(bg_refs[1]) # Background Brown
        dist2 = np.sqrt(np.sum((img_center - ref2)**2, axis=2))
        p_mean2 = np.mean(dist2[mask_center > 0.5])
        
        std_val = np.std(profile[valid_indices]) if len(valid_indices) > 0 else 0
        
        # PRIMARY FILTER: If it matches background color, it's definitely empty
        # Threshold 35.0 allows for better separation of Rare 1
        if p_mean2 < 35.0:
            level = 0
            final_peaks = []
        
        
        # 9. Slot Type Detection (Dedicated Category Crop)
        slot_type, cat_conf = self._detect_slot_type(category_img)
        
        # If no level, force type to none
        if level == 0:
            slot_type = "none"
            cat_conf = 1.0 # Empty slots are "certainly" none
        profile_b64 = self._get_debug_profile_b64(profile, final_peaks, level)
            
        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(f"  Final Scen: Peaks={final_peaks}, Count={len(final_peaks)} => Lv{level}, Type={slot_type}\n")
            
        confidence = float(min(1.0, p_max / 120.0)) if level > 0 else 1.0
        return [{
            "level": level, 
            "confidence": confidence, 
            "cat_confidence": cat_conf,
            "profile_b64": profile_b64, 
            "type": slot_type, 
            "debug": {
                "std": float(std_val),
                "bg": float(p_mean2)
            }
        }]

    def _detect_slot_type(self, subicon_area):
        """Detects if slot is weapon or armor type using the dedicated category crop."""
        if subicon_area is None or subicon_area.size == 0:
            return "armor", 0.0
        
        if self.weapon_template is None or self.armor_template is None:
            return "armor", 0.0 # Default if no templates

        # Ensure search area is at least the size of the template
        th, tw = self.weapon_template.shape[:2]
        ih, iw = subicon_area.shape[:2]
        if ih < th or iw < tw:
            subicon_area = cv2.resize(subicon_area, (tw, th), interpolation=cv2.INTER_CUBIC)
            
        # Multi-scale matching or simple template matching
        res_w = cv2.matchTemplate(subicon_area, self.weapon_template, cv2.TM_CCOEFF_NORMED)
        res_a = cv2.matchTemplate(subicon_area, self.armor_template, cv2.TM_CCOEFF_NORMED)
        
        min_val_w, max_val_w, min_loc_w, max_loc_w = cv2.minMaxLoc(res_w)
        min_val_a, max_val_a, min_loc_a, max_loc_a = cv2.minMaxLoc(res_a)
        
        # Threshold for detection
        threshold = 0.70 # Optimized for high-resolution 67.0s templates
        max_conf = float(max(max_val_w, max_val_a))
        
        if max_val_w > threshold and max_val_w > max_val_a:
            return "weapon", max_conf
        elif max_val_a > threshold:
            return "armor", max_conf
        
        return "none", max_conf # Default to none if matching is weak

    def _get_debug_profile_b64(self, profile, peaks, level):
        canvas_h, canvas_w = 60, len(profile) * 6
        canvas = np.zeros((canvas_h, canvas_w, 3), dtype=np.uint8)
        
        p_max = np.max(profile)
        fixed_max = max(50.0, p_max * 1.2)
        
        for i, val in enumerate(profile):
            draw_val = min(fixed_max, val)
            bar_h = int((draw_val / fixed_max) * (canvas_h - 10))
            cv2.rectangle(canvas, (i*6 + 1, canvas_h - bar_h), ((i+1)*6 - 1, canvas_h), (255, 255, 255), -1)
            
        for p in peaks:
            cv2.circle(canvas, (p*6 + 3, 5), 2, (0, 0, 255), -1)
            
        _, buffer = cv2.imencode('.png', canvas)
        img_b64 = base64.b64encode(buffer).decode('utf-8')
        return img_b64
