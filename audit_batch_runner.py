import subprocess
import json
import os
import sys
from pathlib import Path

# Resolve adapter path from environment
GLOBAL_SCRIPTS = os.getenv("GLOBAL_SCRIPTS")
if not GLOBAL_SCRIPTS:
    # Fallback/Error depends on requirements, but for public safety we error
    raise EnvironmentError("GLOBAL_SCRIPTS environment variable not set.")

ADAPTER_PATH = os.path.join(GLOBAL_SCRIPTS, "ollama_adapter.py")
FILE_LIST_PATH = "audit_files_final.txt"
OUTPUT_PATH = "audit_results_raw.json"

if sys.stdout.encoding != "utf-8":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

def main():
    if not os.path.exists(FILE_LIST_PATH):
        print(f"File list not found: {FILE_LIST_PATH}")
        return

    with open(FILE_LIST_PATH, "r", encoding="utf-8-sig") as f:
        files = [line.strip() for line in f if line.strip()]

    if os.path.exists(OUTPUT_PATH):
        with open(OUTPUT_PATH, "r", encoding="utf-8") as f:
            try:
                all_results = json.load(f)
            except:
                all_results = {}
    else:
        all_results = {}

    total = len(files)
    
    # Binary extensions to skip
    skip_extensions = {'.webp', '.png', '.jpg', '.jpeg', '.ico', '.pyc', '.so', '.dll', '.exe', '.woff', '.woff2', '.ttf'}

    for idx, file_path in enumerate(files):
        if file_path in all_results:
            print(f"[{idx+1}/{total}] Already audited: {file_path}")
            continue

        ext = os.path.splitext(file_path)[1].lower()
        if ext in skip_extensions:
            continue

        if not os.path.exists(file_path):
            continue

        print(f"[{idx+1}/{total}] Auditing: {file_path}", flush=True)
        try:
            # Call the designated adapter script
            result = subprocess.check_output(
                ["python", ADAPTER_PATH, "sec-audit", file_path],
                stderr=subprocess.STDOUT,
                encoding="utf-8"
            )
            # The adapter outputs JSON
            findings = json.loads(result)
            all_results[file_path] = findings
            
            # Incremental save
            with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
                json.dump(all_results, f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            print(f"Error auditing {file_path}: {str(e)}", flush=True)

    print(f"Audit completed. Results saved to {OUTPUT_PATH}")

if __name__ == "__main__":
    main()
