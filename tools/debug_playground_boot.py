import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
cmd = ["cmd", "/c", "npx", "@wp-playground/cli", "server", "--port", "9400"]

p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=str(ROOT))
for _ in range(25):
    line = p.stdout.readline()
    if line:
        print("OUT:", line.strip())
    time.sleep(1)
p.terminate()
