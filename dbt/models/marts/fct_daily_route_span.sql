-- Indicateurs 1 et 2 : courses programmées, premier et dernier départ.
-- Grain : une ligne par date de service x ligne x famille de service (AMI, SCO, RSG).
select
    sd.service_date,
    isodow(sd.service_date) as iso_weekday,
    t.route_id,
    r.route_short_name,
    t.service_family,
    count(*) as trip_count,
    min(t.first_departure_seconds) as first_departure_seconds,
    max(t.first_departure_seconds) as last_departure_seconds,
    {{ seconds_to_hhmm('min(t.first_departure_seconds)') }} as first_departure,
    {{ seconds_to_hhmm('max(t.first_departure_seconds)') }} as last_departure
from {{ ref('int_service_dates') }} as sd
inner join {{ ref('int_trips') }} as t
    on t.service_id = sd.service_id
inner join {{ ref('stg_routes') }} as r
    on r.route_id = t.route_id
group by all
