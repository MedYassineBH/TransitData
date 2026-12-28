WITH reference_day AS (
    SELECT *
    FROM read_parquet(?)
),

comparison_day AS (
    SELECT *
    FROM read_parquet(?)
)

SELECT
    COALESCE(r.route_id, c.route_id) AS route_id,
    COALESCE(r.route_short_name, c.route_short_name) AS route_name,

    COALESCE(r.trip_count, 0) AS reference_trips,
    COALESCE(c.trip_count, 0) AS comparison_trips,

    COALESCE(c.trip_count, 0)
        - COALESCE(r.trip_count, 0) AS difference,

    ROUND(
        100.0
        * (COALESCE(c.trip_count, 0) - COALESCE(r.trip_count, 0))
        / NULLIF(COALESCE(r.trip_count, 0), 0),
        2
    ) AS variation_pct

FROM reference_day AS r
FULL OUTER JOIN comparison_day AS c
    ON r.route_id = c.route_id

ORDER BY difference, route_id