-- Indicateur 6 : part des points d'arrêt encore desservis en soirée.
-- Périmètre : réseau régulier (famille « Régulier »). Soirée = un départ à partir de 21:00.
-- Dénominateur : points d'arrêt desservis au moins une fois ce jour-là.

{% set evening_start = 21 * 3600 %}

with stop_day as (
    select
        service_date,
        stop_id,
        max(departure_seconds) >= {{ evening_start }} as served_in_evening
    from {{ ref('int_stop_departures') }}
    where service_family = 'Régulier'
    group by all
)

select
    service_date,
    isodow(service_date) as iso_weekday,
    count(*) as stops_served,
    count(*) filter (where served_in_evening) as stops_served_evening,
    round(count(*) filter (where served_in_evening) / count(*), 4) as evening_share
from stop_day
group by all
