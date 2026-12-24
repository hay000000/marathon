-- 접수 마감일이 접수 시작일보다 앞서면 안 됩니다
select race_id, name, reg_start, reg_end
from {{ ref('race_calendar') }}
where reg_start is not null and reg_end is not null and reg_end < reg_start
