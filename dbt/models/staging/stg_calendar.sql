-- Calendrier régulier : jours de la semaine et période de validité de chaque service.
select
    service_id,
    monday = '1' as monday,
    tuesday = '1' as tuesday,
    wednesday = '1' as wednesday,
    thursday = '1' as thursday,
    friday = '1' as friday,
    saturday = '1' as saturday,
    sunday = '1' as sunday,
    cast(strptime(start_date, '%Y%m%d') as date) as start_date,
    cast(strptime(end_date, '%Y%m%d') as date) as end_date
from {{ source('gtfs', 'calendar') }}
