"""Оновлює py/manifest.json: вміст усіх .py/.json-файлів пакета smgn.

Завантажувач (app/bridge/py-core.js) бере вихідні тексти пакета одним запитом
з manifest.json: {"package", "files": {шлях: текст}} — замість ~55 окремих
запитів до .py. Запускати після кожної зміни в py/smgn/:
    python3 tools/build_manifest.py
Перевірка актуальності (для CI): python3 tools/build_manifest.py --check
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = os.path.join(ROOT, "py")


def collect():
    files = {}
    for d, _, names in os.walk(os.path.join(PY, "smgn")):
        if "__pycache__" in d:
            continue
        for n in sorted(names):
            if n.endswith((".py", ".json")):
                full = os.path.join(d, n)
                with open(full, encoding="utf-8") as f:
                    files[os.path.relpath(full, PY).replace(os.sep, "/")] = f.read()
    return dict(sorted(files.items()))


def build():
    files = collect()
    with open(os.path.join(PY, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump({"package": "smgn", "files": files}, f, ensure_ascii=False, indent=0)
        f.write("\n")
    return files


if __name__ == "__main__":
    if "--check" in sys.argv[1:]:
        with open(os.path.join(PY, "manifest.json"), encoding="utf-8") as f:
            ok = json.load(f).get("files") == collect()
        print("manifest.json актуальний" if ok else "manifest.json застарів: запустіть python3 tools/build_manifest.py", file=sys.stderr)
        sys.exit(0 if ok else 1)
    print(len(build()), "files", file=sys.stderr)
