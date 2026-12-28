-- Un intervalle est positif, et le médian ne dépasse jamais le maximal.
select *
from {{ ref('fct_route_headways') }}
where median_headway_minutes <= 0
   or median_headway_minutes > max_headway_minutes
