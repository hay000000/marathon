-- 원본에서 (사이트, 사이트 안 id)가 겹치면 안 됩니다
select source, source_id, count(*) as n
from {{ source('marathon', 'source_race') }}
group by 1, 2
having count(*) > 1
