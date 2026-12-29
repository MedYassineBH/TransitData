-- Une ligne par passage d'une course à un arrêt.
-- Les horaires sont convertis en secondes depuis minuit du jour de service.
select
    trip_id,
    stop_id,
    cast(stop_sequence as integer) as stop_sequence,
    {{ gtfs_time_to_seconds('arrival_time') }} as arrival_seconds,
    {{ gtfs_time_to_seconds('departure_time') }} as departure_seconds,
    -- Vide = 0 (montée normale), selon la norme GTFS.
    cast(coalesce(nullif(pickup_type, ''), '0') as integer) as pickup_type,
    cast(coalesce(nullif(drop_off_type, ''), '0') as integer) as drop_off_type,
    cast(nullif(timepoint, '') as integer) as timepoint
from {{ source('gtfs', 'stop_times') }}
