-- Tracés des lignes pour la carte : un point GPS par ligne.
-- Un tracé (shape_id) = un chemin ; une ligne peut en avoir plusieurs (sens, variantes).
-- Pour la couche de tracés d'Azure Maps : identifiant de chemin = shape_id,
-- ordre des points = point_sequence.
with route_shapes as (
    -- Sans service_family : un même tracé sert parfois au réseau régulier ET au
    -- transport à la demande, ce qui dupliquait les points (repéré par un test).
    select distinct route_id, shape_id
    from {{ ref('stg_trips') }}
    where shape_id is not null and shape_id <> ''
)

select
    rs.route_id,
    rs.shape_id,
    sh.point_sequence,
    sh.latitude,
    sh.longitude
from route_shapes as rs
inner join {{ ref('stg_shapes') }} as sh
    on sh.shape_id = rs.shape_id
