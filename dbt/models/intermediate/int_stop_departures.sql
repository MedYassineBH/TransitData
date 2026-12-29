-- Un départ réel possible : une course, un jour, un arrêt où l'on peut monter sans réserver.
-- pickup_type = 0 : montée normale (1 = interdite, ex. terminus ; 2 = sur réservation).
select
    t.service_date,
    t.trip_id,
    t.route_id,
    t.direction_id,
    t.service_family,
    st.stop_id,
    st.departure_seconds
from {{ ref('int_trip_dates') }} as t
inner join {{ ref('stg_stop_times') }} as st
    on st.trip_id = t.trip_id
where st.pickup_type = 0
