-- =========================================================================
-- Gold Layer Transformation: HD Map QA Summary & Road Feature Inventory
-- Project: nuscenes-hdmap-qa-pipeline
-- Description: Aggregates Silver Parquet tables into a city-level
--              road-surface feature summary and QA defect report.
-- =========================================================================

CREATE OR REPLACE TABLE `nuscenes-hdmap-qa.nuscenes_hdmap.gold_city_qa_summary`
CLUSTER BY city AS
WITH feature_counts AS (
  SELECT
    city,
    COUNT(*) AS total_features,
    COUNTIF(layer = 'stop_line') AS stop_lines,
    COUNTIF(layer = 'ped_crossing') AS ped_crossings,
    COUNTIF(layer = 'lane_divider') AS lane_dividers,
    COUNTIF(layer = 'road_divider') AS road_dividers,
    COUNTIF(layer = 'road_segment') AS road_segments,
    COUNTIF(layer = 'walkway') AS walkways,
    COUNTIF(layer = 'carpark_area') AS carpark_areas
  FROM `nuscenes-hdmap-qa.nuscenes_hdmap.silver_features`
  GROUP BY city
),
geometry_counts AS (
  SELECT
    p.city,
    COUNT(DISTINCT p.polygon_token) AS total_polygons,
    ROUND(AVG(p.exterior_node_count), 2) AS avg_nodes_per_polygon,
    COUNTIF(p.hole_count > 0) AS polygons_with_holes
  FROM `nuscenes-hdmap-qa.nuscenes_hdmap.silver_polygons` p
  GROUP BY p.city
),
defect_counts AS (
  SELECT
    city,
    COUNT(*) AS total_defects,
    COUNTIF(check_name = 'degenerate_polygon') AS degenerate_polygons,
    COUNTIF(check_name = 'degenerate_line') AS degenerate_lines,
    COUNTIF(check_name LIKE 'orphaned_%') AS orphaned_node_refs,
    COUNTIF(check_name LIKE 'missing_%') AS missing_geometry_refs
  FROM `nuscenes-hdmap-qa.nuscenes_hdmap.qa_defect_report`
  GROUP BY city
)
SELECT
  f.city,
  f.total_features,
  f.stop_lines,
  f.ped_crossings,
  f.lane_dividers,
  f.road_dividers,
  f.road_segments,
  f.walkways,
  f.carpark_areas,
  g.total_polygons,
  g.avg_nodes_per_polygon,
  g.polygons_with_holes,
  COALESCE(d.total_defects, 0) AS total_defects,
  COALESCE(d.degenerate_polygons, 0) AS degenerate_polygons,
  COALESCE(d.degenerate_lines, 0) AS degenerate_lines,
  COALESCE(d.orphaned_node_refs, 0) AS orphaned_node_refs,
  COALESCE(d.missing_geometry_refs, 0) AS missing_geometry_refs,
  ROUND(
    100.0 * (g.total_polygons - COALESCE(d.degenerate_polygons, 0)) / NULLIF(g.total_polygons, 0),
    4
  ) AS polygon_pass_rate_pct
FROM feature_counts f
LEFT JOIN geometry_counts g ON f.city = g.city
LEFT JOIN defect_counts d ON f.city = d.city;