-- Une ligne par course, enrichie de son premier départ et de sa dernière arrivée.

with stop_bounds as (
    select
        trip_id,
        min(stop_sequence) as first_sequence,
        max(stop_sequence) as last_sequence,
        count(*) as stop_count
    from {{ ref('stg_stop_times') }}
    group by trip_id
),

first_stop as (
    -- Départ au premier arrêt de la course.
    select st.trip_id, st.departure_seconds as first_departure_seconds
    from {{ ref('stg_stop_times') }} as st
    inner join stop_bounds as b
        on st.trip_id = b.trip_id
       and st.stop_sequence = b.first_sequence
),

last_stop as (
    -- Arrivée au terminus.
    select st.trip_id, st.arrival_seconds as last_arrival_seconds
    from {{ ref('stg_stop_times') }} as st
    inner join stop_bounds as b
        on st.trip_id = b.trip_id
       and st.stop_sequence = b.last_sequence
)

select
    t.trip_id,
    t.route_id,
    t.service_id,
    t.service_family,
    t.direction_id,
    b.stop_count,
    f.first_departure_seconds,
    l.last_arrival_seconds
from {{ ref('stg_trips') }} as t
inner join stop_bounds as b on t.trip_id = b.trip_id
inner join first_stop as f on t.trip_id = f.trip_id
inner join last_stop as l on t.trip_id = l.trip_id
