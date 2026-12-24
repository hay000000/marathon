-- 종목 표기가 통일됐는지: 풀코스·half·10km 같은 원래 표기가 남아 있으면 실패
select race_id, name, c as course
from {{ ref('race_calendar') }}, unnest(courses) as c
where lower(replace(c, ' ', '')) ~ '^(풀코스|풀마라톤|full|half|하프코스|\d+(\.\d+)?km)$'
