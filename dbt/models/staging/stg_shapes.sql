-- Tracé géographique : suite ordonnée de points GPS pour chaque shape_id.
select
    shape_id,
    cast(shape_pt_sequence as integer) as point_sequence,
    cast(shape_pt_lat as double) as latitude,
    cast(shape_pt_lon as double) as longitude
from {{ source('gtfs', 'shapes') }}
