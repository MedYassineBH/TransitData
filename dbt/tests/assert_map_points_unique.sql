-- La carte relie les points d'un tracé dans l'ordre de point_sequence :
-- un doublon dessinerait un aller-retour parasite.
select layer, route_id, feature_id, point_sequence
from {{ ref('fct_map_points') }}
group by all
having count(*) > 1
