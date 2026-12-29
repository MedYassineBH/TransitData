-- Ne s'applique qu'à l'instantané Ametis du 2 novembre 2026.
{{ config(enabled=(var('source_id') == 'ametis')) }}

-- Non-régression : dbt doit retrouver les chiffres déjà publiés dans le README,
-- calculés à l'étape précédente par scripts/explore_calendars.py.
-- Le test échoue s'il renvoie au moins une ligne.
with expected(service_date, trips, routes) as (
    values
        (date '2026-11-03', 1450, 39),
        (date '2026-11-04', 1436, 39),
        (date '2026-11-07', 1016, 29),
        (date '2026-11-08', 315, 14)
),

actual as (
    select
        service_date,
        sum(trip_count) as trips,
        count(*) as routes
    from {{ ref('fct_daily_route_offer') }}
    group by service_date
)

select e.*, a.trips as actual_trips, a.routes as actual_routes
from expected as e
left join actual as a using (service_date)
where a.trips is distinct from e.trips
   or a.routes is distinct from e.routes
