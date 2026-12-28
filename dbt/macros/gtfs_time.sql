{#
  Horaires GTFS : 'HH:MM:SS' où HH peut dépasser 23.
  '25:10:00' = 1 h 10 le lendemain, mais la course appartient au jour de service précédent.
  On convertit donc en secondes depuis minuit du jour de service, sans passer par un type TIME
  (qui refuserait 25:10:00).
#}
{% macro gtfs_time_to_seconds(column) -%}
    (
        cast(split_part({{ column }}, ':', 1) as integer) * 3600
        + cast(split_part({{ column }}, ':', 2) as integer) * 60
        + cast(split_part({{ column }}, ':', 3) as integer)
    )
{%- endmacro %}

{# Secondes -> texte 'HH:MM' lisible, en gardant les heures > 24 (ex. '24:37'). #}
{% macro seconds_to_hhmm(column) -%}
    (
        lpad(cast({{ column }} // 3600 as varchar), 2, '0')
        || ':'
        || lpad(cast(({{ column }} % 3600) // 60 as varchar), 2, '0')
    )
{%- endmacro %}
