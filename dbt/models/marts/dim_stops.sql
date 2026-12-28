-- Dimension arrêt : points d'arrêt (location_type 0) avec leurs coordonnées,
-- et le nom de la station qui les regroupe quand elle existe.
select
    s.stop_id,
    s.stop_name,
    s.stop_lat as latitude,
    s.stop_lon as longitude,
    s.parent_station,
    p.stop_name as station_name
from {{ ref('stg_stops') }} as s
left join {{ ref('stg_stops') }} as p
    on p.stop_id = s.parent_station
where s.location_type = 0
