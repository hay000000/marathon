-- 원본(합친 대회)에 앞뒤가 바뀐 접수 기간이 있으면 알려 줍니다. stg_race에서 비우므로 경고만 합니다
{{ config(severity='warn') }}
select race_key, name, reg_start, reg_end, source_urls
from {{ source('marathon', 'race') }}
where reg_end < reg_start
