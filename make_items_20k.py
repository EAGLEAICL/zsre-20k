"""Build the published item view from the payload gold file, and re-verify the
duplicate split that ERRATUM-2026-12-26.md reports."""
import json
import pathlib
from collections import defaultdict

HERE = pathlib.Path(__file__).resolve().parent

gold = json.loads((HERE / "gold.from.payload.json").read_text(encoding="utf-8"))["items"]
assert len(gold) == 20000, len(gold)

items = []
for i, g in enumerate(gold):
    items.append(
        {
            "index": i,
            "id": g.get("id", f"zsre|{i}"),
            "src": g["src"],
            "rephrase": g["rephrase"],
            "loc": g["loc"],
            "ans": g["ans"],
            "loc_ans": g["loc_ans"],
        }
    )

out = HERE / "items_20k.json"
out.write_text(json.dumps(items, ensure_ascii=False, indent=0), encoding="utf-8")
print("wrote", out.name, out.stat().st_size, "bytes,", len(items), "items")

# --- re-verify the duplicate split from this published file alone ---
deleted = json.loads((HERE / "deletion_ids.json").read_text(encoding="utf-8"))
if isinstance(deleted, dict):
    deleted = deleted.get("ids") or deleted.get("deleted") or next(iter(deleted.values()))
deleted = [int(x) for x in deleted]
print("deleted rows:", len(deleted))

# answer -> kept row indices, excluding the deleted rows
by_ans = defaultdict(list)
dset = set(deleted)
for i, it in enumerate(items):
    if i in dset:
        continue
    by_ans[" ".join(it["ans"].lower().split())].append(i)

contaminated, clean = [], []
for i in deleted:
    key = " ".join(items[i]["ans"].lower().split())
    (contaminated if by_ans.get(key) else clean).append(i)

print(f"duplicate answer survives in a kept row: {len(contaminated)}")
print(f"clean delete (answer nowhere else):     {len(clean)}")
print("clean rows:", clean)
print("first 5 contaminated with twin:", [(i, by_ans[" ".join(items[i]['ans'].lower().split())][0]) for i in contaminated[:5]])

# unique kept rows carrying a deleted fact's answer
deleted_ans = {" ".join(items[i]["ans"].lower().split()) for i in deleted}
twins = sum(1 for i, it in enumerate(items) if i not in dset and " ".join(it["ans"].lower().split()) in deleted_ans)
print("unique kept rows whose answer belongs to a deleted fact:", twins)
