-- Une ligne par ligne de bus, avec des types exploitables.
select
    route_id,
    agency_id,
    route_short_name,
    route_long_name,
    cast(route_type as integer) as route_type,
    route_color,
    route_text_color
from {{ source('gtfs', 'routes') }}
