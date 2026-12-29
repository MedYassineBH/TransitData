-- Couche unique pour la carte en relief (visuel Python de Power BI).
-- Un visuel Python ne reçoit qu'une seule table : on y empile donc
--   * les points GPS des tracés (layer = 'trace'),
--   * un point par arrêt et par ligne (quais fusionnés), avec ses départs moyens par jour (layer = 'stop').
-- Seules les lignes régulières sont gardées : famille « Régulier » et plus de 2 courses
-- médianes en semaine (les navettes M1, M2, NAVC, T38... n'ont que des courses occasionnelles).
-- Grain : layer x route_id x feature_id x point_sequence.

with regular_routes as (
    select route_id
    from {{ ref('fct_route_daytype_offer') }}
    where service_family = 'Régulier'
      and median_weekday_trips > 2
),

period as (
    select count(distinct service_date) as day_count
    from {{ ref('int_trip_dates') }}
),

traces as (
    select
        'trace' as layer,
        p.route_id,
        p.shape_id as feature_id,
        p.point_sequence,
        p.latitude,
        p.longitude,
        cast(null as double) as departures_per_day
    from {{ ref('fct_route_shape_points') }} as p
    inner join regular_routes using (route_id)
),

stops as (
    -- Un arrêt = un nom d'arrêt (ou sa station quand elle existe), pas un quai :
    -- les deux quais d'un même arrêt, de part et d'autre de la rue, sont fusionnés
    -- en une seule colonne placée entre les deux, avec la somme de leurs départs.
    select
        'stop' as layer,
        d.route_id,
        coalesce(s.station_name, s.stop_name) as feature_id,
        0 as point_sequence,
        avg(s.latitude) as latitude,
        avg(s.longitude) as longitude,
        -- moyenne sur toute la période, jours sans service compris
        sum(d.departure_count) / max(p.day_count) as departures_per_day
    from {{ ref('fct_stop_route_departures') }} as d
    inner join regular_routes using (route_id)
    inner join {{ ref('dim_stops') }} as s using (stop_id)
    cross join period as p
    where d.service_family = 'Régulier'
    group by d.route_id, coalesce(s.station_name, s.stop_name)
)

select * from traces
union all
select * from stops
