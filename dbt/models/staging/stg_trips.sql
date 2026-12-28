-- Une ligne par modèle de course (trip).
-- Le préfixe de service_id distingue le réseau principal (AMI) et le scolaire (SCO).
select
    trip_id,
    route_id,
    service_id,
    split_part(service_id, ':', 1) as service_family,
    trip_headsign,
    cast(direction_id as integer) as direction_id,
    shape_id
from {{ source('gtfs', 'trips') }}
