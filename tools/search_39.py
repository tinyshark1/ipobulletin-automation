import os
from pathlib import Path

for root_dir in [Path("C:/Users/Raj K Verma/Downloads"), Path("C:/Users/Raj K Verma/Desktop"), Path("C:/Users/Raj K Verma")]:
    try:
        for item in root_dir.iterdir():
            if "3.9" in item.name or "ipobulletin" in item.name.lower():
                print(item)
    except Exception as e:
        pass
