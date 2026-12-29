-- Indicateur 5 : courses qui démarrent à chaque heure.
-- Grain : date x ligne x famille x heure. L'heure 24 = minuit à 1 h, encore rattaché au jour de service.
select
    t.service_date,
    t.route_id,
    r.route_short_name,
    t.service_family,
    t.first_departure_seconds // 3600 as departure_hour,
    count(*) as trip_count
from {{ ref('int_trip_dates') }} as t
inner join {{ ref('stg_routes') }} as r on r.route_id = t.route_id
group by all
