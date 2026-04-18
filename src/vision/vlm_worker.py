import ollama
import base64
import os
import io
from PIL import Image

class VLMWorker:
    def __init__(self, model_name="qwen3-vl"):
        self.model_name = model_name

    def analyze_crop(self, crop_image_bytes, prompt):
        """
        Sends a crop to the VLM and returns the text response.
        crop_image_bytes: bytes of the image (e.g. PNG)
        """
        try:
            response = ollama.chat(
                model=self.model_name,
                messages=[{
                    'role': 'user',
                    'content': prompt,
                    'images': [crop_image_bytes]
                }],
                options={
                    'keep_alive': 0
                }
            )
            return response['message']['content']
        except Exception as e:
            return f"VLM Error: {e}"

    def recognize_skill(self, crop_bytes):
        """全体のスキルエリアを解析する（従来互換）"""
        prompt = "この画像に書かれているモンスターハンターのスキル名とレベルを正確に読み取ってください。存在するスキルのみを挙げ、空き枠については無視してください。漢字一文字まで厳密に、例:『回避距離UP 1』のような形式で答えてください。万が一解読不能な場合のみ『Unknown』としてください。"
        return self.analyze_crop(crop_bytes, prompt)

    def verify_skill_line(self, crop_bytes):
        """特定の1行（スキル名またはレベル部分）を解析する"""
        prompt = """この画像に書かれているテキストを正確に読み取ってください。
モンスターハンターのスキル名、またはレベルの数値が書かれています。
余計な解説は不要です。読み取った文字だけを返してください。
例1: 回避距離UP
例2: 3
わからない場合は 'Unknown' と返してください。"""
        return self.analyze_crop(crop_bytes, prompt)

    def count_slots(self, crop_bytes):
        prompt = """あなたはモンスターハンターワイルズ（MHW:Wilds）の画像解析専門家です。
与えられた画像（護石のスロット行）を見て、スロットの「レベル」と「タイプ（武/防）」を判定してください。

【スロットの判別基準】
1. **武（Weapon）**: スロットの銀色の枠の中に「剣（Sword）」のアイコンが入っています。
2. **防（Armor）**: 一般的なスロットで、盾や六角形の宝石アイコンが入っています。

各スロット（左から最大3つ）について、以下の形式のJSONで出力してください：
{"slots": [{"type": "weapon"|"armor", "level": 1|2|3}, ...]}
スロットがない（— ハイフン）場合は、そのスロットをリストに含めないでください。
"""
        return self.analyze_crop(crop_bytes, prompt)

if __name__ == "__main__":
    print("VLM Worker initialized.")
