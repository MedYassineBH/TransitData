-- Passages par arrêt : nombre de départs possibles (montée sans réservation)
-- par date, point d'arrêt et famille de service. Sert aux colonnes 3D de la carte.
select
    service_date,
    stop_id,
    service_family,
    count(*) as departure_count
from {{ ref('int_stop_departures') }}
group by all
