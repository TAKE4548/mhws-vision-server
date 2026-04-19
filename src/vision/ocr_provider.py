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
            # PaddleOCR 2.7.x arguments
            self._name_reader = PaddleOCR(
                use_angle_cls=True, 
                lang='japan', 
                use_gpu=self.use_gpu,
                enable_mkldnn=False,
                show_log=False
            )
        return self._name_reader

    @property
    def lv_reader(self) -> PaddleOCR:
        """EN reader for levels and rarity. Usually keeps on CPU to avoid VRAM contention."""
        if self._lv_reader is None:
            # Force CPU for level reader as per original implementation's comment
            self._lv_reader = PaddleOCR(
                use_angle_cls=True, 
                lang='en', 
                use_gpu=False,
                enable_mkldnn=False,
                show_log=False
            )
        return self._lv_reader

    def ocr_name(self, image):
        res = self.name_reader.ocr(image, cls=True)
        return res if res else []

    def ocr_lv(self, image):
        res = self.lv_reader.ocr(image, cls=True)
        return res if res else []
