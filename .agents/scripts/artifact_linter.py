import os
import subprocess
import sys
from pathlib import Path

# Path resolved via environment variable set by the agent
GLOBAL_SCRIPTS = os.getenv("GLOBAL_SCRIPTS")
if not GLOBAL_SCRIPTS:
    print("Error: GLOBAL_SCRIPTS environment variable not set.")
    sys.exit(1)

GLOBAL_LINTER = os.path.join(GLOBAL_SCRIPTS, "artifact_linter.py")

def run_linter():
    if not Path(GLOBAL_LINTER).exists():
        print(f"Error: Global linter not found at {GLOBAL_LINTER}")
        sys.exit(1)
        
    # Pass all arguments to the global linter
    result = subprocess.run([sys.executable, GLOBAL_LINTER] + sys.argv[1:])
    sys.exit(result.returncode)

if __name__ == "__main__":
    run_linter()
