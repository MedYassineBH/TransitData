-- Départs par date, point d'arrêt et ligne. Relié à dim_routes : choisir une ligne
-- dans un segment ne garde que ses arrêts sur la carte, colorés à sa couleur.
select
    service_date,
    stop_id,
    route_id,
    service_family,
    count(*) as departure_count
from {{ ref('int_stop_departures') }}
group by all
