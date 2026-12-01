import json
import numpy as np

rng = np.random.default_rng(20261130)
x = rng.normal(size=10)
print(x.mean())
json.dump({"mean": float(x.mean())}, open("stages/s1/out.json", "w"))
