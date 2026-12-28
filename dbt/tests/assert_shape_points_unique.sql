-- Dans un tracé, chaque numéro de point n'apparaît qu'une fois par ligne de bus.
select route_id, shape_id, point_sequence, count(*) as n
from {{ ref('fct_route_shape_points') }}
group by all
having count(*) > 1
