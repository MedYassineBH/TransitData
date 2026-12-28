-- Dimension ligne : une ligne par ligne de bus, avec ses libellés et ses couleurs officielles.
-- route_color_hex sert de couleur de la ligne dans Power BI ; route_text_color_hex est la couleur
-- de texte lisible posée dessus (noir sur les lignes jaunes, blanc ailleurs), fournie par le GTFS.
-- route_color_soft_hex est la même couleur éclaircie (55 % de blanc) pour le week-end dans les graphiques.
with rgb as (
    select
        *,
        ('0x' || substr(route_color, 1, 2))::integer as r,
        ('0x' || substr(route_color, 3, 2))::integer as g,
        ('0x' || substr(route_color, 5, 2))::integer as b
    from {{ ref('stg_routes') }}
)
select
    route_id,
    route_short_name,
    route_long_name,
    route_short_name || ' · ' || route_long_name as route_label,
    route_type,
    '#' || route_color as route_color_hex,
    '#' || coalesce(nullif(route_text_color, ''), 'FFFFFF') as route_text_color_hex,
    printf(
        '#%02X%02X%02X',
        round(r + (255 - r) * 0.55)::integer,
        round(g + (255 - g) * 0.55)::integer,
        round(b + (255 - b) * 0.55)::integer
    ) as route_color_soft_hex
from rgb
