import cv2
import numpy as np
from PIL import Image, ImageEnhance

class ImageProcessor:
    """Handles image preprocessing for OCR and TTA (Test-Time Augmentation)."""

    @staticmethod
    def preprocess_for_ocr(img, padding=10, upscale=2):
        """Adds padding and upscaling to improve OCR accuracy on small crops."""
        if img is None or img.size == 0:
            return img
        
        # 1. Padding (White border)
        img = cv2.copyMakeBorder(
            img, padding, padding, padding, padding, 
            cv2.BORDER_CONSTANT, value=[255, 255, 255]
        )
        
        # 2. Upscaling (Optional/Auto)
        h, w = img.shape[:2]
        if h < 60: # Threshold for upscaling
            img = cv2.resize(
                img, (int(w * upscale), int(h * upscale)), 
                interpolation=cv2.INTER_LINEAR
            )
            
        return img

    @staticmethod
    def generate_tta_variations(crop):
        """Generates variations of the input image for Test-Time Augmentation."""
        if crop is None or crop.size == 0:
            return []
        
        # Convert to PIL Image for easier enhancement
        pil_img = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
        
        variations = []
        # 1. Original
        variations.append(("original", crop))
        
        # PIL-based enhancements
        # 2-4. Brightness
        for b in [0.8, 1.2, 1.4]:
            enhancer = ImageEnhance.Brightness(pil_img)
            aug_pil = enhancer.enhance(b)
            variations.append((f"brightness_{b}", cv2.cvtColor(np.array(aug_pil), cv2.COLOR_RGB2BGR)))
            
        # 5-6. Contrast
        for c in [0.8, 1.2]:
            enhancer = ImageEnhance.Contrast(pil_img)
            aug_pil = enhancer.enhance(c)
            variations.append((f"contrast_{c}", cv2.cvtColor(np.array(aug_pil), cv2.COLOR_RGB2BGR)))
            
        # 7. Sharpness
        enhancer = ImageEnhance.Sharpness(pil_img)
        aug_pil = enhancer.enhance(2.0)
        variations.append(("sharpness_2.0", cv2.cvtColor(np.array(aug_pil), cv2.COLOR_RGB2BGR)))
        
        # 8. Grayscale (CV2)
        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
        gray_3ch = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        variations.append(("grayscale", gray_3ch))
        
        # 9. Adaptive Thresholding
        thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
        thresh_3ch = cv2.cvtColor(thresh, cv2.COLOR_GRAY2BGR)
        variations.append(("threshold", thresh_3ch))
        
        # 10-11. Upscale
        h, w = crop.shape[:2]
        up2 = cv2.resize(crop, (int(w*2.0), int(h*2.0)), interpolation=cv2.INTER_CUBIC)
        variations.append(("upscale_2.0", up2))
        up3 = cv2.resize(crop, (int(w*3.0), int(h*3.0)), interpolation=cv2.INTER_CUBIC)
        variations.append(("upscale_3.0", up3))

        # 12. Histogram Equalization
        ycrcb = cv2.cvtColor(crop, cv2.COLOR_BGR2YCrCb)
        ycrcb[:,:,0] = cv2.equalizeHist(ycrcb[:,:,0])
        eq = cv2.cvtColor(ycrcb, cv2.COLOR_YCrCb2BGR)
        variations.append(("hist_eq", eq))
        
        return variations

    @staticmethod
    def extract_frame(video_path: str, timestamp_ms: int) -> np.ndarray:
        """Extracts a frame from a video at a specific timestamp (ms)."""
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            return None
        
        cap.set(cv2.CAP_PROP_POS_MSEC, timestamp_ms)
        ret, frame = cap.read()
        cap.release()
        
        if not ret:
            return None
        return frame

    @staticmethod
    def crop_and_encode_webp(img: np.ndarray, x: int, y: int, w: int, h: int) -> bytes:
        """Crops an image and encodes it as WebP format."""
        if img is None or img.size == 0:
            return None
        
        # Ensure cropping is within bounds
        img_h, img_w = img.shape[:2]
        x1 = max(0, min(x, img_w))
        y1 = max(0, min(y, img_h))
        x2 = max(0, min(x + w, img_w))
        y2 = max(0, min(y + h, img_h))
        
        crop = img[y1:y2, x1:x2]
        
        if crop.size == 0:
            return None
            
        # Try OpenCV WebP encoding
        success, buffer = cv2.imencode(".webp", crop, [cv2.IMWRITE_WEBP_QUALITY, 90])
        if success:
            return buffer.tobytes()
        
        # Fallback to PIL
        try:
            from PIL import Image
            from io import BytesIO
            pil_img = Image.fromarray(cv2.cvtColor(crop, cv2.COLOR_BGR2RGB))
            output = BytesIO()
            pil_img.save(output, format="WEBP", quality=90)
            return output.getvalue()
        except Exception:
            return None
