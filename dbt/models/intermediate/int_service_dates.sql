-- Une ligne par service et par date où il circule réellement.
-- Règle GTFS : (jours prévus par calendar + ajouts) - retraits.

with calendar_days as (
    -- Toutes les dates de la période de validité de chaque service.
    select
        c.*,
        cast(d.day as date) as service_date
    from {{ ref('stg_calendar') }} as c
    cross join generate_series(c.start_date, c.end_date, interval 1 day) as d(day)
),

regular as (
    -- On garde les dates dont le jour de la semaine est coché.
    select service_id, service_date
    from calendar_days
    where case isodow(service_date)
        when 1 then monday
        when 2 then tuesday
        when 3 then wednesday
        when 4 then thursday
        when 5 then friday
        when 6 then saturday
        when 7 then sunday
    end
),

added as (
    select service_id, service_date
    from {{ ref('stg_calendar_dates') }}
    where exception_type = 1
),

removed as (
    select service_id, service_date
    from {{ ref('stg_calendar_dates') }}
    where exception_type = 2
)

select service_id, service_date from regular
union
select service_id, service_date from added
except
select service_id, service_date from removed
