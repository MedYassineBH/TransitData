{{ config(materialized='table') }}
-- Une ligne par course réellement programmée un jour donné.
-- Certains GTFS publient la même course sous deux services actifs le même jour
-- (Ginko : S16027J124V9349585 et S16055J4V9349585, même véhicule-course V9349585).
-- Sans dédoublonnage, la course compterait deux fois et l'attente entre deux bus
-- tomberait à 0 minute. Quand des courses identiques (même jour, ligne, sens,
-- premier départ, dernière arrivée et nombre d'arrêts) viennent de services
-- différents, on ne garde que celles du premier service. Deux courses identiques
-- d'un même service restent : ce sont deux bus (Ametis : renfort scolaire T39).
with trip_dates as (
    select
        sd.service_date,
        t.*
    from {{ ref('int_service_dates') }} as sd
    inner join {{ ref('int_trips') }} as t
        on t.service_id = sd.service_id
    -- Période d'analyse du réseau (config/<réseau>.json) : certains GTFS ne sont complets
    -- que sur une partie des dates qu'ils couvrent (Ginko : du 21/12/2026 au 14/02/2027).
    where sd.service_date between date '{{ var("analysis_start", "1900-01-01") }}'
                              and date '{{ var("analysis_end", "2999-12-31") }}'
),

ranked as (
    select
        *,
        min(service_id) over (
            partition by service_date, route_id, direction_id,
                         first_departure_seconds, last_arrival_seconds, stop_count
        ) as kept_service_id
    from trip_dates
)

select * exclude (kept_service_id)
from ranked
where service_id = kept_service_id
