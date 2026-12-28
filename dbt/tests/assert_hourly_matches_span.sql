-- Répartir les courses par heure ne doit ni en perdre ni en ajouter.
with hourly as (
    select service_date, route_id, service_family, sum(trip_count) as trips
    from {{ ref('fct_hourly_departures') }}
    group by all
)

select s.service_date, s.route_id, s.service_family, s.trip_count, h.trips
from {{ ref('fct_daily_route_span') }} as s
full outer join hourly as h using (service_date, route_id, service_family)
where s.trip_count is distinct from h.trips
