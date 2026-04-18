import argparse
import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
import json
import cv2
import sys
import numpy as np
from tqdm import tqdm
import torch
import yaml

# Package level imports
from vision.slot_detector import SlotDetector
from vision.vlm_worker import VLMWorker
from vision.master_matcher import MasterMatcher
from vision.ocr_provider import OCRProvider
from vision.image_processor import ImageProcessor
from vision.pipeline import TalismanPipeline

try:
    from src.data.config_schema import TalismanConfig
except ImportError:
    try:
        from data.config_schema import TalismanConfig
    except ImportError:
        # Handle direct execution/testing
        sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
        from data.config_schema import TalismanConfig

class InferenceEngine:
    """
    Facade for the Talisman recognition pipeline.
    Maintains backward compatibility while delegating core logic to specialized components.
    """
    def __init__(self, model_name="qwen3-vl", master_path="src/data/talisman_master.json", gpu=None, skip_vlm=False):
        self.model_name = model_name
        self.master_path = master_path
        self.skip_vlm = skip_vlm
        
        # GPU detection
        if gpu is None:
            gpu = torch.cuda.is_available()
        self.gpu = gpu
        
        print(f"[InferenceEngine] Initializing with GPU: {self.gpu}")
        
        # Initialize components
        self.ocr_provider = OCRProvider(use_gpu=self.gpu)
        self.slot_detector = SlotDetector(os.path.join("assets", "templates", "slots"))
        self.vlm_worker = VLMWorker(model_name)
        self.master_matcher = MasterMatcher(master_path)
        
        # Paths for config
        self.roi_config_path = os.path.join(os.path.dirname(master_path), "roi_config.json")
        self.config_path = os.path.join(os.path.dirname(master_path), "config.yaml")
        
        # Load Config
        self.config = self._load_config()
        
        # Initialize Pipeline
        self.pipeline = TalismanPipeline(
            ocr_provider=self.ocr_provider,
            slot_detector=self.slot_detector,
            master_matcher=self.master_matcher,
            engine_config=self.config.engine
        )

    def _load_config(self) -> TalismanConfig:
        """Loads configuration from YAML, with automatic migration from JSON."""
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, 'r', encoding='utf-8') as f:
                    data = yaml.safe_load(f)
                    return TalismanConfig(**data)
            except Exception as e:
                print(f"[InferenceEngine] Failed to load {self.config_path}: {e}")
        
        if os.path.exists(self.roi_config_path):
            try:
                with open(self.roi_config_path, 'r', encoding='utf-8') as f:
                    json_data = json.load(f)
                    if "slots" in json_data and "slot_grid" not in json_data:
                        json_data["slot_grid"] = {
                            "x_start": json_data["slots"].get("x_start", 152),
                            "y_start": json_data["slots"].get("y_start", 21),
                            "slot_w": 28, "slot_h": 28, "gap": 4
                        }
                    config = TalismanConfig(**json_data)
                    self.save_config(config)
                    print(f"[InferenceEngine] Migrated {self.roi_config_path} to {self.config_path}")
                    return config
            except Exception as e:
                print(f"[InferenceEngine] Failed to migrate {self.roi_config_path}: {e}")

        return TalismanConfig()

    def save_config(self, config: TalismanConfig):
        """Saves configuration to YAML."""
        with open(self.config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config.model_dump(), f, allow_unicode=True, sort_keys=False)

    def analyze_frame(self, frame):
        """
        Processes a single BGR frame and returns a structured result.
        Delegates work to the internal TalismanPipeline.
        """
        return self.pipeline.process(frame, self.config)

    def resolve_consensus(self, classical_data, vlm_raw_response):
        """Backward compatible method for VLM consensus."""
        return self.pipeline.validation_service.resolve_vlm_consensus(
            classical_data, vlm_raw_response, self.model_name
        )

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--image_dir", default="captured_charms")
    parser.add_argument("--output", default="goseki_ensemble_results.json")
    parser.add_argument("--model", default="qwen3-vl")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--gpu", action="store_true", default=None, help="Enable GPU acceleration")
    parser.add_argument("--no-gpu", action="store_false", dest="gpu", help="Disable GPU acceleration")
    parser.add_argument("--skip-vlm", action="store_true", help="Bypass VLM analysis (OCR Only)")
    args = parser.parse_args()

    engine = InferenceEngine(model_name=args.model, gpu=args.gpu, skip_vlm=args.skip_vlm)

    image_paths = sorted([os.path.join(args.image_dir, f) for f in os.listdir(args.image_dir) if f.endswith('.png')])
    if args.limit: image_paths = image_paths[:args.limit]

    results = []
    print(f"Starting Ensemble Analysis on {len(image_paths)} images...")
    for path in tqdm(image_paths):
        img = cv2.imread(path)
        data = engine.analyze_frame(img)
        if data:
            data['filename'] = os.path.basename(path)
            results.append(data)
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"Done. Results saved to {args.output}")

if __name__ == "__main__":
    main()
