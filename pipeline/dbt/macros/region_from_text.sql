{#- 글(대회명 + 장소)에서 국내 지역 이름을 찾습니다. 없으면 null (= 해외로 봄). vars.regions 순서대로 먼저 나오는 것 -#}
{% macro region_from_text(text) -%}
case
{%- for r in var('regions') %}
  when strpos({{ text }}, '{{ r }}') > 0 then '{{ r }}'
{%- endfor %}
end
{%- endmacro %}

{% macro region_list(extra=[]) -%}
{%- for r in var('regions') + extra %}'{{ r }}'{{ ", " if not loop.last }}{% endfor -%}
{%- endmacro %}
