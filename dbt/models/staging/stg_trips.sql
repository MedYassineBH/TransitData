-- Une ligne par modèle de course (trip), avec sa famille de service.
-- La famille vient des règles du réseau (seed service_family_rules) :
--   par préfixe de service_id (Ametis : AMI, SCO, RSG) ou par type de ligne (715 = à la demande).
-- Une course qu'aucune règle ne classe appartient au réseau régulier.
with trips as (
    select
        t.trip_id,
        t.route_id,
        t.service_id,
        t.trip_headsign,
        cast(nullif(t.direction_id, '') as integer) as direction_id,
        nullif(t.shape_id, '') as shape_id,
        cast(r.route_type as varchar) as route_type
    from {{ source('gtfs', 'trips') }} as t
    left join {{ source('gtfs', 'routes') }} as r on t.route_id = r.route_id
),

rules as (
    select rule, match_value, service_family
    from {{ ref('service_family_rules') }}
    where source_id = '{{ var("source_id") }}'
)

select
    t.trip_id,
    t.route_id,
    t.service_id,
    coalesce(by_type.service_family, by_prefix.service_family, 'Régulier') as service_family,
    t.trip_headsign,
    t.direction_id,
    t.shape_id
from trips as t
left join rules as by_type
    on by_type.rule = 'route_type' and by_type.match_value = t.route_type
left join rules as by_prefix
    on by_prefix.rule = 'service_prefix'
   and by_prefix.match_value = split_part(t.service_id, ':', 1)
