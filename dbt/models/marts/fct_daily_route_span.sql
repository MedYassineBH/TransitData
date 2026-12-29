-- Indicateurs 1 et 2 : courses programmées, premier et dernier départ.
-- Grain : une ligne par date de service x ligne x famille de service (Régulier, Scolaire, À la demande).
select
    t.service_date,
    isodow(t.service_date) as iso_weekday,
    t.route_id,
    r.route_short_name,
    t.service_family,
    count(*) as trip_count,
    min(t.first_departure_seconds) as first_departure_seconds,
    max(t.first_departure_seconds) as last_departure_seconds,
    {{ seconds_to_hhmm('min(t.first_departure_seconds)') }} as first_departure,
    {{ seconds_to_hhmm('max(t.first_departure_seconds)') }} as last_departure
from {{ ref('int_trip_dates') }} as t
inner join {{ ref('stg_routes') }} as r
    on r.route_id = t.route_id
group by all
