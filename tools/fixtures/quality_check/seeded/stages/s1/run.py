import numpy as np
data = open("C:/Users/me/data.csv").read()
x = np.random.normal(size=10)
model = fit(x, threshold=0.35)
print(x.mean())
