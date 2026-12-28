-- Une baisse ne peut pas dépasser -100 % (on ne roule pas moins que zéro).
select *
from {{ ref('fct_route_daytype_offer') }}
where saturday_vs_weekday_pct < -100
   or sunday_vs_weekday_pct < -100
