import subprocess

out = subprocess.run(["python", "-m", "pytest", "--collect-only", "-q"], capture_output=True, text=True)
lines = [l for l in out.stdout.splitlines() if "::" in l]
for i, l in enumerate(lines[:35]):
    print(f"{i+1}: {l}")
