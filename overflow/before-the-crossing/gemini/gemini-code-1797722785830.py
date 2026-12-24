import os, sys
from pathlib import Path

print("Python:", sys.version)
print("CWD:", os.getcwd())
print("/tmp contents:", os.listdir("/tmp") if Path("/tmp").exists() else "none")
for mod in ("numpy", "scipy", "PIL", "av", "pydantic"):
    try:
        m = __import__(mod)
        print(mod, getattr(m, "__version__", "ok"))
    except ImportError as e:
        print(mod, "MISSING:", e)