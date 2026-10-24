import os
from dotenv import load_dotenv

load_dotenv()

for k in ["GITHUB_TOKEN", "GH_TOKEN", "GIT_TOKEN"]:
    val = os.getenv(k)
    print(f"{k}: {'SET (len=' + str(len(val)) + ')' if val else 'NOT SET'}")
