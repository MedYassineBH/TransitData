-- Indicateur 6, détaillé par ligne : pour chaque ligne régulière et chaque jour,
-- combien de ses arrêts ont encore un départ de cette ligne à partir de 21:00.
-- Relié à dim_routes : le segment Ligne filtre cet indicateur, contrairement à
-- fct_evening_stop_coverage qui compte les arrêts du réseau entier.

{% set evening_start = 21 * 3600 %}

with route_stop_day as (
    select
        service_date,
        route_id,
        stop_id,
        max(departure_seconds) >= {{ evening_start }} as served_in_evening
    from {{ ref('int_stop_departures') }}
    where service_family = 'Régulier'
    group by all
)

select
    service_date,
    route_id,
    count(*) as stops_served,
    count(*) filter (where served_in_evening) as stops_served_evening
from route_stop_day
group by all
