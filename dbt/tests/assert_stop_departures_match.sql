-- Le total des départs par arrêt doit égaler le nombre de lignes de int_stop_departures.
select 1
from (select sum(departure_count) as n from {{ ref('fct_stop_daily_departures') }}) as a,
     (select count(*) as n from {{ ref('int_stop_departures') }}) as b
where a.n <> b.n
