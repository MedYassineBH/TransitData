-- Par ligne, les arrêts desservis en soirée ne dépassent jamais les arrêts desservis,
-- et une ligne n'a jamais plus d'arrêts desservis en soirée que tout le réseau.
select r.service_date
from {{ ref('fct_route_evening_coverage') }} as r
left join {{ ref('fct_evening_stop_coverage') }} as n using (service_date)
where r.stops_served_evening > r.stops_served
   or r.stops_served_evening > n.stops_served_evening
