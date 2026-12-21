"""Assign vN per printed design. Compare to the last published tag, never a draft."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[1]
HW = ROOT / "hardware"
PRINT = HW / "print"
MANIFEST = HW / "part-versions.json"
# Stable assembly IDs must stay intact in CATProduct links and BOM joins.
PARTS = {
    "chassis": ("섀시", "Chassis_MG996R_v1_Turn50"),
    "left": ("왼쪽 너클", "Knuckle_L_730_v1"),
    "right": ("오른쪽 너클", "Knuckle_R_730_v1"),
    "tie": ("타이로드", "Tie_Rod_Turn50"),
    "push": ("푸시로드", "Pushrod_Mirror_662_v2"),
    "horn": ("서보 혼", "MG996R_25T_Turn50"),
    "cover": ("커버", "RC_Bison_Pickup"),
    "glassL": ("왼쪽 옆창", "RC_Bison_Glass_L_v1"),
    "glassR": ("오른쪽 옆창", "RC_Bison_Glass_R_v1"),
}
PLATES = {"Complete": list(PARTS)[:6], "Steering": list(PARTS)[1:6],
          "Knuckles": ["left", "right"], "Chassis": ["chassis"], "Cover": ["cover"],
          "Glass": ["glassL", "glassR"]}
FIRST = "rc-v1.0.30"


def require(ok, msg):
    if not ok:
        raise SystemExit(msg)


def git_bytes(ref, path):
    return subprocess.check_output(
        ["git", "show", f"{ref}:{path.relative_to(ROOT).as_posix()}"], cwd=ROOT)


def mesh(data):
    require(len(data) >= 84, "Invalid STL")
    count = struct.unpack_from("<I", data, 80)[0]
    require(count and len(data) == 84 + count * 50, "Expected binary STL")
    return [tuple(row[3:12]) for row in struct.iter_unpack("<12fH", data[84:])]


def signature(data):
    # Ignore STL header, face order, normal records, and start vertex.
    facets = []
    for row in mesh(data):
        vertices = sorted(tuple(0.0 if x == 0 else x for x in row[i:i+3]) for i in (0, 3, 6))
        facets.append(b"".join(struct.pack("<fff", *v) for v in vertices))
    return hashlib.sha256(b"".join(sorted(facets))).hexdigest()


def identification_cut(key, a, b):
    # Only missing marks on previously released, unmarked components. Keep
    # assembly compatibility if the entire difference consists of these recesses.
    marks = {
        "push": ((12.59, 61.56, 54.35, 19.38, 67.48, 54.55), 2.96825),
        "cover": ((-57.8, -101, 103, -50.2, -100.6, 108), 7.32903),
    }
    if key not in marks or (b - a).volume() > 1e-5:
        return False
    bounds, volume = marks[key]
    cut = a - b
    return (abs(cut.volume() - volume) < .0001
            and all(abs(x - y) < .011 for x, y in zip(cut.bounding_box(), bounds))
            and len([c for c in cut.decompose() if c.volume() > 1e-5]) == 2)


def changed(before, after, missing_mark=None):
    if before == after or signature(before) == signature(after):
        return False
    # A fresh tessellation may describe the same solid. Do not bump on a raw hash.
    import manifold3d as md
    import numpy as np

    def solid(data):
        coords = np.array(mesh(data), dtype=np.float32).reshape(-1, 3)
        points, idx = np.unique(coords, axis=0, return_inverse=True)
        part = md.Manifold(md.Mesh(points, idx.reshape(-1, 3).astype(np.uint32)))
        require(part.status() == md.Error.NoError and part.volume() > 0, "Invalid solid")
        return part

    a, b = solid(before), solid(after)
    if identification_cut(missing_mark, a, b):
        return False
    return (a - b).volume() + (b - a).volume() > 0.001


def clean(name):
    return re.sub(r"_v[1-9]\d*(?=_|$)", "", name)


def stamp(ids, parts):
    tags = [parts[k]["version"] for k in ids]
    if len(set(tags)) == 1:
        return tags[0]
    return "-".join(k + v for k, v in zip(ids, tags))


def build(base, update=False, checked=False):
    bootstrap = base == FIRST
    old = {} if bootstrap else json.loads(git_bytes(base, MANIFEST))
    parts, moves, plates, updates = {}, {}, {}, set()
    for key, (label, uid) in PARTS.items():
        was = old.get("parts", {}).get(key)
        added = key in {"glassL", "glassR"} and base == "rc-v1.0.31" and not was
        require(bootstrap or was or added, f"{key} missing from {base}")
        stem = clean(uid)
        prev = was["stem"] if was else uid
        meshes = [p for p in (PRINT / "STL").glob("*.stl") if clean(p.stem) == stem]
        require(len(meshes) == 1, f"{key}: keep exactly one STL")
        p = meshes[0]
        step = PRINT / "STEP" / (p.stem + ".stp")
        prior_mesh = None if added else git_bytes(base, PRINT / "STL" / (prev + ".stl"))
        now = p.read_bytes()
        if was:
            require(was["geometry"] == signature(prior_mesh), f"Invalid base mesh for {key}")
        delta = prior_mesh is not None and changed(prior_mesh, now, key if base == "rc-v1.0.34" else None)
        if delta or (was and prior_mesh != now):
            updates.add(key)
            require(step.read_bytes() != git_bytes(base, PRINT / "STEP" / (prev + ".stp")),
                    f"{key}: refresh STEP and STL together")
        rev = int(was["version"][1:]) if was else 1
        tag = f"v{rev + int(delta)}"
        new = f"{stem}_{tag}"
        parts[key] = dict(name=label, assembly_id=uid, version=tag, stem=new,
                          geometry=signature(now), step_sha256=hashlib.sha256(step.read_bytes()).hexdigest())
        for f in (p, step):
            moves[f] = f.with_name(new + f.suffix)
    require(len(list((PRINT / "STL").glob("*.stl"))) == len(parts), "Unregistered printed part")
    for f in sorted(PRINT.glob("*/*/*.3mf")):
        plate = next((k for k in PLATES if f"_{k}_" in f.name), None)
        require(plate, f"Unknown plate {f}")
        ids = PLATES[plate]
        prefix = re.match(r"^(.+?_(?:P[12]S)(?:_44C)?)", f.name)
        require(prefix, f"Unrecognized plate {f.name}")
        suffix = ".gcode.3mf" if f.name.endswith(".gcode.3mf") else ".3mf"
        stem = prefix.group(1).removesuffix("_44C")
        dest = f.with_name(stem + "_" + stamp(ids, parts) + suffix)
        new_plate = bootstrap or any(k not in old["parts"] for k in ids)
        prior = f.with_name(stem + ("" if new_plate else "_" + stamp(ids, old["parts"])) + suffix)
        if not new_plate and not subprocess.run(["git", "cat-file", "-e",
                f"{base}:{prior.relative_to(ROOT).as_posix()}"], cwd=ROOT, stderr=subprocess.DEVNULL).returncode == 0:
            prior = prior.with_name(prior.name.replace(stem + "_", stem + "_44C_", 1))
        if updates.intersection(ids) and subprocess.run(["git", "cat-file", "-e",
                f"{base}:{prior.relative_to(ROOT).as_posix()}"], cwd=ROOT,
                stderr=subprocess.DEVNULL).returncode == 0:
            require(git_bytes(base, prior) != f.read_bytes(), f"Outdated plate {f.name}")
        moves[f] = dest
        plates[dest.relative_to(PRINT).as_posix()] = ids
    require(len(set(moves.values())) == len(moves), "Duplicate versioned paths")
    versions = {k: v["version"] for k, v in parts.items()}
    present = json.loads(MANIFEST.read_text("utf8")) if MANIFEST.exists() else {}
    fits = present.get("cad_fit", {})
    if checked:
        fits = versions
    elif parts != present.get("parts"):
        fits = {}
    payload = dict(baseline=FIRST, parts=parts, cad_fit=fits, plates=plates)
    import zipfile
    from xml.etree import ElementTree as ET
    for src, dst in moves.items():
        if not dst.name.endswith(".3mf") or ".gcode." in dst.name:
            continue
        ids = plates[dst.relative_to(PRINT).as_posix()]
        with zipfile.ZipFile(src) as z:
            model = ET.fromstring(z.read("Metadata/model_settings.config"))
        labels = [o.find("metadata[@key='name']").get("value") for o in model.findall("object")]
        require(sorted(labels) == sorted(parts[k]["stem"] for k in ids),
                f"3MF component versions disagree with the manifest: {src.name}")
    paths = {}
    summary = " · ".join(f"{p['name']} {p['version']}" for p in parts.values())
    fit_label = "CAD 조립 확인" if fits == versions else "CAD 조립 미확인"
    start, end = "<!-- rc-parts -->", "<!-- /rc-parts -->"
    detail = ["## 부품별 버전", "", f"**{fit_label}** · 실물 출력 공차와 내구성은 별도 확인이 필요하다.", "",
              "| 부품 | 버전 | 다운로드 |", "| --- | --- | --- |"]
    for item in parts.values():
        stem = item["stem"]
        detail.append(f"| {item['name']} | **{item['version']}** | [STEP](print/STEP/{stem}.stp) · [STL](print/STL/{stem}.stl) |")
    detail += ["", "최초 기준은 rc-v1.0.30의 일곱 부품을 각각 v1로 잡았다. 버전은 같은 부품 안에서만 비교한다. 번호가 다른 부품끼리도 위 조합으로 검수할 수 있다. 조립 STEP ID와 CATIA 참조 이름은 부품표에서 확인한다. 출력 방향·색상·프리셋 변경은 형상 버전을 올리지 않는다.", "",
               "새 판본을 준비할 때는 직전 공개 태그를 기준으로 `python tools/part_versions.py --base <태그> --update`를 실행한다. 변경된 조합을 CAD로 확인한 뒤에만 `--confirm-fit`을 추가한다. 배포 전 같은 태그로 옵션 없이 검사한다. 형상이 달라진 경우 NumPy와 manifold3d가 필요하다."]

    bom = HW / "bom.csv"
    table = list(csv.reader(io.StringIO(bom.read_text("utf-8-sig"))))
    if "부품 버전" not in table[0]:
        table[0].append("부품 버전")
        for row in table[1:]:
            row.append("")
    col = table[0].index("부품 버전")
    ref = table[0].index("조립 STEP ID")
    for info in parts.values():
        rows = [row for row in table[1:] if row[ref] == info["assembly_id"]]
        require(len(rows) == 1, f"Missing BOM row: {info['name']}")
        rows[0][col] = info["version"]
    buf = io.StringIO()
    csv.writer(buf, lineterminator="\n").writerows(table)
    paths[bom] = buf.getvalue().encode("utf-8-sig")
    paths[MANIFEST] = (json.dumps(payload, ensure_ascii=False, indent=2) + "\n").encode()
    for doc in (ROOT / "README.md", HW / "README.md", HW / "vehicle-spec.md"):
        text = doc.read_text("utf8")
        for src, dst in moves.items():
            text = text.replace("print/" + src.relative_to(PRINT).as_posix(),
                                "print/" + dst.relative_to(PRINT).as_posix())
        if doc.name == "README.md":
            lines = detail if doc.parent == HW else [f"**[{fit_label}](hardware/README.md#부품별-버전)** · {summary}"]
            block = "\n".join([start, *lines, end])
            if start in text:
                require(text.count(start) == text.count(end) == 1, "Check version block")
                text = text[:text.index(start)] + block + text[text.index(end)+len(end):]
            else:
                a, b = text.split("\n", 1)
                text = a + "\n\n" + block + "\n" + b
        paths[doc] = text.encode()
    for src, dst in moves.items():
        if src == dst:
            continue
        require(update and not dst.exists() and src.resolve().is_relative_to(PRINT.resolve())
                and not src.is_symlink() and dst.parent == src.parent, f"Expected {dst.name}")
        src.rename(dst)
    for f, content in paths.items():
        if f.exists() and f.read_bytes().replace(b"\r\n", b"\n") == content:
            continue
        require(update, f"Run --update for {f.name}")
        f.write_bytes(content)
    print(" · ".join(f"{p['name']} {p['version']}" for p in parts.values()))
    require(fits == versions, "CAD fit pending. Verify this combination before --confirm-fit.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--base", required=True, help="Previous published rc-v* tag")
    cli.add_argument("--update", action="store_true", help="Update versioned exports, BOM and links")
    cli.add_argument("--confirm-fit", action="store_true", help="Record a completed CAD assembly check")
    args = cli.parse_args()
    require(not args.confirm_fit or args.update, "Use --confirm-fit with --update")
    build(args.base, args.update, args.confirm_fit)
