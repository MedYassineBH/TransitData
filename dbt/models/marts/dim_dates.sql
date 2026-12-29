-- Dimension date : une ligne par jour où au moins une course circule, avec des libellés en français
-- pour le tableau de bord.
with dates as (
    select distinct service_date
    from {{ ref('int_trip_dates') }}
)

select
    service_date,
    isodow(service_date) as iso_weekday,
    case isodow(service_date)
        when 1 then 'Lundi' when 2 then 'Mardi' when 3 then 'Mercredi'
        when 4 then 'Jeudi' when 5 then 'Vendredi' when 6 then 'Samedi'
        else 'Dimanche'
    end as day_name,
    case
        when isodow(service_date) = 6 then 'Samedi'
        when isodow(service_date) = 7 then 'Dimanche'
        else 'Semaine'
    end as day_type,
    year(service_date) as year,
    month(service_date) as month,
    strftime(service_date, '%Y-%m') as year_month
from dates
