import sys, faulthandler, hashlib, numpy as np
faulthandler.enable()
art = sys.argv[1]; D = np.load(__file__.replace("probe.py", "p.npz")); n = len(D.files) // 2; X = []
for i in range(n):
    print('letzte', i, D[f'a{i}'].shape, flush=True)
    a, b = D[f"a{i}"], D[f"b{i}"]
    if art == "numpy": x = np.linalg.lstsq(a, b, rcond=-1)[0]
    elif art == "qr": q, r = np.linalg.qr(a); x = np.linalg.solve(r, q.T @ b)
    else:
        import scipy.linalg as sl; x = sl.lstsq(a, b, lapack_driver=art)[0]
    X.append(x)
print("ok", art, n, hashlib.md5(np.concatenate(X).tobytes()).hexdigest()[:8], hashlib.md5(np.round(np.concatenate(X), 5).tobytes()).hexdigest()[:8])
