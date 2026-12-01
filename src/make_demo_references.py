"""One-time step: save every country's real outline for the demo (data/demo/references.json).

Usage:  python src/make_demo_references.py      (needs requirements.txt)

Uses the experiment's own loader, scope rules and alignment, so the demo scores against the same
shapes. The 24 experiment countries keep their configured specs; the others get the same default
scope sentence as select_countries.default_scope.
"""
import json

import yaml

from draw_test import COUNTRIES
from groundtruth import ROOT, _parts, load_countries, load_reference, lookup

NE_NAMES = {"Cote d'Ivoire": "Ivory Coast", "Sao Tome and Principe": "São Tomé and Principe",
            "United States": "United States of America"}
OUT = ROOT / "data" / "demo" / "references.json"


def polygons(geom):
    return list(geom.geoms) if hasattr(geom, "geoms") else [geom]


def main():
    chosen = {c["name"]: c for c in load_countries()}
    overrides = {c["name"]: c for c in
                 yaml.safe_load((ROOT / "configs" / "scope_overrides.yaml").read_text("utf-8"))["countries"]}
    out, missing = {}, []
    for name in COUNTRIES:
        spec = dict(chosen.get(name) or overrides.get(name) or {"name": name})
        if name in NE_NAMES:
            spec.setdefault("ne_name", NE_NAMES[name])
        try:
            raw = _parts(lookup(spec.get("ne_name", name))[1])
            ref = load_reference(spec)
        except (KeyError, ValueError):
            missing.append(name)
            continue
        if "scope" not in spec:
            if len(raw) == 1:
                spec["scope"] = "the whole country"
            elif len(polygons(ref)) == 1:
                spec["scope"] = "the main landmass only (leave out small islands)"
            else:
                spec["scope"] = "the main landmasses only (leave out small islands)"
        # Centroid at the origin, area 1 (D-011). y points up.
        k = ref.area ** -0.5
        cx, cy = ref.centroid.x, ref.centroid.y
        rings = [[[round((x - cx) * k, 5), round((y - cy) * k, 5)] for x, y in p.exterior.coords]
                 for p in polygons(ref)]
        out[name] = {"scope": spec["scope"], "rings": rings}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(f"Saved {len(out)} countries to {OUT} ({OUT.stat().st_size / 1e6:.1f} MB). Not found: {missing}")


if __name__ == "__main__":
    main()
