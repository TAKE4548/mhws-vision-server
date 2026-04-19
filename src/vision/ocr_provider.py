import os
from paddleocr import PaddleOCR

class OCRProvider:
    """Provides OCR capabilities using PaddleOCR with optimized device management."""
    
    def __init__(self, use_gpu: bool = False):
        self.use_gpu = use_gpu
        self._name_reader = None
        self._lv_reader = None

    @property
    def name_reader(self) -> PaddleOCR:
        """JP reader for skill names."""
        if self._name_reader is None:
            # PaddleOCR 3.x (PaddleX) arguments
            device = "gpu" if self.use_gpu else "cpu"
            self._name_reader = PaddleOCR(
                use_textline_orientation=True, 
                lang='japan', 
                device=device
            )
        return self._name_reader

    @property
    def lv_reader(self) -> PaddleOCR:
        """EN reader for levels and rarity. Usually keeps on CPU to avoid VRAM contention."""
        if self._lv_reader is None:
            # Force CPU for level reader as per original implementation's comment
            self._lv_reader = PaddleOCR(
                use_textline_orientation=True, 
                lang='en', 
                device='cpu'
            )
        return self._lv_reader

    def ocr_name(self, image):
        res = self.name_reader.ocr(image)
        return res if res else []

    def ocr_lv(self, image):
        res = self.lv_reader.ocr(image)
        return res if res else []
