import datetime, json, os, pathlib
cat = json.loads((pathlib.Path(os.environ["LOCALAPPDATA"]) / "strehl" / "projects.json").read_text(encoding="utf-8"))
lab = {r["directory"].split("\\")[-1]: r["label"] for r in cat["runs"]}
ver = {v["id"]: v for v in cat["photo_versions"]}
for e in sorted(cat["photo_exports"], key=lambda e: e["created"]):
    v = ver.get(e["version"]); run = v["owner"].get("run", "").split("\\")[-1] if v else "?"
    print(datetime.datetime.fromtimestamp(e["created"]).strftime("%m-%d %H:%M"), lab.get(run, "?")[:28], run[-12:], e["path"].split("\\")[-1])
