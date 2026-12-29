-- Une ligne par ligne de bus ou de tram, avec des types exploitables.
-- Couleurs absentes : bleu nuit pour la ligne, blanc pour le texte.
select
    route_id,
    agency_id,
    route_short_name,
    route_long_name,
    cast(route_type as integer) as route_type,
    upper(coalesce(nullif(route_color, ''), '22364F')) as route_color,
    upper(coalesce(nullif(route_text_color, ''), 'FFFFFF')) as route_text_color
from {{ source('gtfs', 'routes') }}
