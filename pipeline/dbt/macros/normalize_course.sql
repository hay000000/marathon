{#- 종목 표기 맞추기: 풀코스·풀마라톤·42.195K → 풀, 하프·21.1K → 하프, 10km → 10K
    (파이썬 marathon_pipeline.normalize.course 와 같은 규칙) -#}
{% macro normalize_course(col) -%}
case
  when nullif(trim({{ col }}), '') is null then null
  when lower(trim({{ col }})) ~ '^(추후\s*(안내|공지|공개|발표)|미정|미공개|미공표|tbd|tba|-)$' then null
  when lower(replace({{ col }}, ' ', '')) ~ '풀코스|풀마라톤|^풀$|full|^42(\.\d+)?k' then '풀'
  when lower(replace({{ col }}, ' ', '')) ~ '하프|half|^21(\.\d+)?k' then '하프'
  when lower(replace({{ col }}, ' ', '')) ~ '^\d+(\.\d+)?(k|km)$'
    then substring(lower(replace({{ col }}, ' ', '')) from '^(\d+(?:\.\d+)?)') || 'K'
  else trim({{ col }})
end
{%- endmacro %}
