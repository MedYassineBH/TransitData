-- Une seule ligne par ligne de bus et par famille.
select route_id, service_family, count(*) as n
from {{ ref('fct_route_daytype_offer') }}
group by all
having count(*) > 1
