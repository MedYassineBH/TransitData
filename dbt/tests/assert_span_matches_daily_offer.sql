-- Cohérence entre marts : découper par famille ne doit ni perdre ni ajouter de course.
with span as (
    select service_date, route_id, sum(trip_count) as trips
    from {{ ref('fct_daily_route_span') }}
    group by all
)

select o.service_date, o.route_id, o.trip_count, s.trips
from {{ ref('fct_daily_route_offer') }} as o
full outer join span as s using (service_date, route_id)
where o.trip_count is distinct from s.trips
