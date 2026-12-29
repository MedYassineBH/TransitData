-- Offre programmée : nombre de courses par date et par ligne.
-- Une course compte le jour où son service circule.
select
    sd.service_date,
    isodow(sd.service_date) as iso_weekday,
    r.route_id,
    r.route_short_name,
    count(*) as trip_count
from {{ ref('int_trip_dates') }} as sd
inner join {{ ref('stg_trips') }} as t
    on t.trip_id = sd.trip_id
inner join {{ ref('stg_routes') }} as r
    on r.route_id = t.route_id
group by all
