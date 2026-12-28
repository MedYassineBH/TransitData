-- Échoue si une même ligne apparaît deux fois pour une même date.
select service_date, route_id, count(*) as n
from {{ ref('fct_daily_route_offer') }}
group by all
having count(*) > 1
