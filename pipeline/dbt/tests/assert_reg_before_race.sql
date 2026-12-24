-- 접수 시작일이 대회일보다 늦으면 잘못 읽은 값입니다
{{ config(severity='warn') }}
select race_id, name, race_date, reg_start
from {{ ref('race_calendar') }}
where reg_start is not null and reg_start > race_date
