-- Indicateur 4 : évolution de l'offre le week-end, par ligne et par famille.
-- Pour chaque type de jour (semaine, samedi, dimanche), on prend la MÉDIANE du nombre
-- de courses sur toute la période : les jours fériés et les vacances ne la déforment pas.
-- Grain : une ligne par ligne de bus x famille de service.

with all_dates as (
    select distinct service_date
    from {{ ref('int_service_dates') }}
),

route_families as (
    select distinct route_id, route_short_name, service_family
    from {{ ref('fct_daily_route_span') }}
),

daily as (
    -- Une ligne absente un jour = 0 course ce jour-là, pas une valeur manquante.
    -- Sans ce produit cartésien, la médiane ignorerait les jours sans service.
    select
        d.service_date,
        rf.route_id,
        rf.route_short_name,
        rf.service_family,
        case
            when isodow(d.service_date) = 6 then 'saturday'
            when isodow(d.service_date) = 7 then 'sunday'
            else 'weekday'
        end as day_type,
        coalesce(s.trip_count, 0) as trip_count
    from all_dates as d
    cross join route_families as rf
    left join {{ ref('fct_daily_route_span') }} as s
        on s.service_date = d.service_date
       and s.route_id = rf.route_id
       and s.service_family = rf.service_family
),

medians as (
    select
        route_id,
        route_short_name,
        service_family,
        median(trip_count) filter (where day_type = 'weekday') as median_weekday_trips,
        median(trip_count) filter (where day_type = 'saturday') as median_saturday_trips,
        median(trip_count) filter (where day_type = 'sunday') as median_sunday_trips
    from daily
    group by all
)

select
    *,
    -- Variation par rapport à la semaine ; vide si la ligne ne roule pas en semaine.
    round(100.0 * (median_saturday_trips - median_weekday_trips)
        / nullif(median_weekday_trips, 0), 1) as saturday_vs_weekday_pct,
    round(100.0 * (median_sunday_trips - median_weekday_trips)
        / nullif(median_weekday_trips, 0), 1) as sunday_vs_weekday_pct
from medians
