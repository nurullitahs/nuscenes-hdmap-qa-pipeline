import json
from pathlib import Path
import pandas as pd

DATA_DIR = Path("data")
OUT_DIR = Path("output_parquet")
OUT_DIR.mkdir(exist_ok=True)

POLYGON_LAYERS = ["stop_line", "ped_crossing", "road_segment", "walkway", "carpark_area"]
LINE_LAYERS = ["lane_divider", "road_divider"]


def process_map(json_path: Path):
    city = json_path.stem
    print(f"Processing {city}...")

    with open(json_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # 1. Extract Geometry Primitives
    nodes = data.get("node", [])
    lines = data.get("line", [])
    polygons = data.get("polygon", [])

    node_tokens = {n["token"] for n in nodes}
    line_tokens = {l["token"] for l in lines}
    polygon_tokens = {p["token"] for p in polygons}

    # Silver DataFrames
    df_nodes = pd.DataFrame(
        [{"city": city, "node_token": n["token"], "x": n["x"], "y": n["y"]} for n in nodes]
    )
    df_lines = pd.DataFrame(
        [
            {
                "city": city,
                "line_token": l["token"],
                "node_count": len(l.get("node_tokens", [])),
            }
            for l in lines
        ]
    )
    df_polygons = pd.DataFrame(
        [
            {
                "city": city,
                "polygon_token": p["token"],
                "exterior_node_count": len(p.get("exterior_node_tokens", [])),
                "hole_count": len(p.get("holes", [])),
            }
            for p in polygons
        ]
    )

    # 2. Extract Road Features + Run QA Checks
    feature_rows = []
    defects = []

    # QA: Lines
    for l in lines:
        nts = l.get("node_tokens", [])
        if len(nts) < 2:
            defects.append({
                "city": city, "layer": "line", "token": l["token"],
                "check_name": "degenerate_line", "detail": f"Only {len(nts)} node(s)"
            })
        missing = [t for t in nts if t not in node_tokens]
        if missing:
            defects.append({
                "city": city, "layer": "line", "token": l["token"],
                "check_name": "orphaned_node_in_line", "detail": f"{len(missing)} missing node(s)"
            })

    # QA: Polygons
    for p in polygons:
        ents = p.get("exterior_node_tokens", [])
        if len(ents) < 3:
            defects.append({
                "city": city, "layer": "polygon", "token": p["token"],
                "check_name": "degenerate_polygon", "detail": f"Only {len(ents)} node(s)"
            })
        elif ents[0] != ents[-1]:
            defects.append({
                "city": city, "layer": "polygon", "token": p["token"],
                "check_name": "unclosed_polygon", "detail": "Start node != end node"
            })
        missing = [t for t in ents if t not in node_tokens]
        if missing:
            defects.append({
                "city": city, "layer": "polygon", "token": p["token"],
                "check_name": "orphaned_node_in_polygon", "detail": f"{len(missing)} missing node(s)"
            })

    # QA: Polygon-based road features (stop_line, ped_crossing, etc.)
    for layer in POLYGON_LAYERS:
        for rec in data.get(layer, []):
            poly_tok = rec.get("polygon_token")
            feature_rows.append({
                "city": city,
                "layer": layer,
                "feature_token": rec["token"],
                "geometry_type": "polygon",
                "geometry_token": poly_tok,
            })
            if not poly_tok or poly_tok not in polygon_tokens:
                defects.append({
                    "city": city, "layer": layer, "token": rec["token"],
                    "check_name": "missing_polygon_ref", "detail": f"polygon_token={poly_tok}"
                })

    # QA: Line-based road features (lane_divider, road_divider)
    for layer in LINE_LAYERS:
        for rec in data.get(layer, []):
            line_tok = rec.get("line_token")
            feature_rows.append({
                "city": city,
                "layer": layer,
                "feature_token": rec["token"],
                "geometry_type": "line",
                "geometry_token": line_tok,
            })
            if not line_tok or line_tok not in line_tokens:
                defects.append({
                    "city": city, "layer": layer, "token": rec["token"],
                    "check_name": "missing_line_ref", "detail": f"line_token={line_tok}"
                })

    df_features = pd.DataFrame(feature_rows)
    df_defects = pd.DataFrame(defects)
    return df_nodes, df_lines, df_polygons, df_features, df_defects


def main():
    all_nodes, all_lines, all_polygons, all_features, all_defects = [], [], [], [], []

    for json_file in sorted(DATA_DIR.glob("*.json")):
        n, l, p, f, d = process_map(json_file)
        all_nodes.append(n)
        all_lines.append(l)
        all_polygons.append(p)
        all_features.append(f)
        if not d.empty:
            all_defects.append(d)

    # Concatenate & write Silver Parquet files
    df_nodes = pd.concat(all_nodes, ignore_index=True)
    df_lines = pd.concat(all_lines, ignore_index=True)
    df_polygons = pd.concat(all_polygons, ignore_index=True)
    df_features = pd.concat(all_features, ignore_index=True)

    df_nodes.to_parquet(OUT_DIR / "silver_nodes.parquet", index=False)
    df_lines.to_parquet(OUT_DIR / "silver_lines.parquet", index=False)
    df_polygons.to_parquet(OUT_DIR / "silver_polygons.parquet", index=False)
    df_features.to_parquet(OUT_DIR / "silver_features.parquet", index=False)

    if all_defects:
        df_defects = pd.concat(all_defects, ignore_index=True)
        df_defects.to_parquet(OUT_DIR / "qa_defect_report.parquet", index=False)
    else:
        df_defects = pd.DataFrame(columns=["city", "layer", "token", "check_name", "detail"])
        df_defects.to_parquet(OUT_DIR / "qa_defect_report.parquet", index=False)

    print("\n=== ETL Complete (Silver Parquet Saved) ===")
    print(f"  silver_nodes.parquet    : {len(df_nodes):,} rows")
    print(f"  silver_lines.parquet    : {len(df_lines):,} rows")
    print(f"  silver_polygons.parquet : {len(df_polygons):,} rows")
    print(f"  silver_features.parquet : {len(df_features):,} rows")
    print(f"  qa_defect_report.parquet: {len(df_defects):,} defects found")

    if not df_defects.empty:
        print("\n=== Defects Breakdown by City & Check ===")
        print(df_defects.groupby(["city", "check_name"]).size().to_string())
    else:
        print("\nAll QA checks passed with 0 defects!")


if __name__ == "__main__":
    main()