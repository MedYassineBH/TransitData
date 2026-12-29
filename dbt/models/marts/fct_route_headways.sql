-- Indicateur 3 : intervalle entre deux passages (attente), médian et maximal.
-- Périmètre : réseau régulier (famille « Régulier »), en journée de 07:00 à 19:00.
-- Grain : date x ligne x sens. Mesuré à l'arrêt de référence = l'arrêt le plus desservi
-- de la ligne dans ce sens ce jour-là (en cas d'égalité, le plus petit stop_id).

{% set window_start = 7 * 3600 %}
{% set window_end = 19 * 3600 %}

with departures as (
    select *
    from {{ ref('int_stop_departures') }}
    where service_family = 'Régulier'
),

stop_counts as (
    select service_date, route_id, direction_id, stop_id, count(*) as departure_count
    from departures
    group by all
),

reference_stop as (
    -- On garde, pour chaque jour, ligne et sens, l'arrêt qui a le plus de départs.
    select service_date, route_id, direction_id, stop_id
    from stop_counts
    qualify row_number() over (
        partition by service_date, route_id, direction_id
        order by departure_count desc, stop_id
    ) = 1
),

window_departures as (
    -- Deux bus au même arrêt à la même minute (renfort) ne réduisent pas l'attente :
    -- on mesure l'écart entre heures de passage distinctes.
    select distinct d.service_date, d.route_id, d.direction_id, d.stop_id, d.departure_seconds
    from departures as d
    inner join reference_stop as r using (service_date, route_id, direction_id, stop_id)
    where d.departure_seconds between {{ window_start }} and {{ window_end }}
),

gaps as (
    -- lag() : départ précédent au même arrêt, même ligne, même sens, même jour.
    select
        *,
        departure_seconds - lag(departure_seconds) over (
            partition by service_date, route_id, direction_id
            order by departure_seconds
        ) as gap_seconds
    from window_departures
)

select
    g.service_date,
    g.route_id,
    r.route_short_name,
    g.direction_id,
    g.stop_id as reference_stop_id,
    s.stop_name as reference_stop_name,
    count(*) as departures_in_window,
    round(median(g.gap_seconds) / 60, 1) as median_headway_minutes,
    round(max(g.gap_seconds) / 60, 1) as max_headway_minutes
from gaps as g
inner join {{ ref('stg_routes') }} as r on r.route_id = g.route_id
inner join {{ ref('stg_stops') }} as s on s.stop_id = g.stop_id
group by all
-- Il faut au moins deux départs pour mesurer un intervalle.
having count(g.gap_seconds) >= 1
