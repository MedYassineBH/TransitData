-- Détailler par ligne ne doit ni perdre ni inventer de départs :
-- pour chaque date, arrêt et famille, la somme par ligne égale le total de fct_stop_daily_departures.
with by_route as (
    select service_date, stop_id, service_family, sum(departure_count) as n
    from {{ ref('fct_stop_route_departures') }}
    group by all
)
select d.service_date, d.stop_id, d.service_family, d.departure_count, r.n
from {{ ref('fct_stop_daily_departures') }} as d
full outer join by_route as r
    using (service_date, stop_id, service_family)
where d.departure_count is distinct from r.n
