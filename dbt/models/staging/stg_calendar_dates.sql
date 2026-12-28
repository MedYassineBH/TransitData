-- Exceptions au calendrier : 1 = service ajouté ce jour, 2 = service retiré ce jour.
select
    service_id,
    cast(strptime(date, '%Y%m%d') as date) as service_date,
    cast(exception_type as integer) as exception_type
from {{ source('gtfs', 'calendar_dates') }}
