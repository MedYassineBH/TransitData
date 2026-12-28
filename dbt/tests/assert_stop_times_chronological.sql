-- Dans une course, on ne repart pas avant d'être arrivé,
-- et chaque arrêt est atteint au plus tôt au départ de l'arrêt précédent.
with ordered as (
    select
        trip_id,
        stop_sequence,
        arrival_seconds,
        departure_seconds,
        lag(departure_seconds) over (
            partition by trip_id order by stop_sequence
        ) as previous_departure
    from {{ ref('stg_stop_times') }}
)

select *
from ordered
where departure_seconds < arrival_seconds
   or arrival_seconds < previous_departure
