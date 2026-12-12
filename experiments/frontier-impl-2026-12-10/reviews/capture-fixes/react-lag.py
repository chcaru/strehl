import importlib.util, sys
spec = importlib.util.spec_from_file_location("m", "host-rule-sim.py")
for sc in ("0.6", "0.7", "0.8", "0.9", "1.0"):
    sys.argv = ["x", "50", sc]
    m = importlib.util.module_from_spec(spec)
    import io, contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        spec.loader.exec_module(m)
    for order in ("fifo", "base"):
        m.checker(order)
        lags = [g["arrives"] - g["at"] for g in m.gs if g["react"]]
        print(f"scale {sc} {order:5s}: reacting-group checks over 60 s: {sum(l > 60 for l in lags)}/{len(lags)}, worst {max(lags):.1f} s")
