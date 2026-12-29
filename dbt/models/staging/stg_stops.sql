-- Arrêts : 0 = point d'arrêt (là où le bus s'arrête), 1 = station regroupant plusieurs points.
select
    stop_id,
    stop_name,
    cast(stop_lat as double) as stop_lat,
    cast(stop_lon as double) as stop_lon,
    cast(coalesce(nullif(location_type, ''), '0') as integer) as location_type,
    nullif(parent_station, '') as parent_station
from {{ source('gtfs', 'stops') }}
