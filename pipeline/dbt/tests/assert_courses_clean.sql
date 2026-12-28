-- 종목 값이 괄호 중간에서 잘리지 않았는지, '추후 안내' 같은 비종목 값이 없는지
select race_id, name, c as course
from {{ ref('race_calendar') }}, unnest(courses) as c
where length(c) - length(replace(c, '(', '')) <> length(c) - length(replace(c, ')', ''))
   or c ~ '^(추후|미정|미공)'
