-- Une part est comprise entre 0 et 1.
select *
from {{ ref('fct_evening_stop_coverage') }}
where evening_share < 0 or evening_share > 1
