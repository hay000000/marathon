-- 공식 링크 확인 결과
select
    url,
    ok          as link_ok,
    status_code,
    final_url,
    checked_at
from {{ source('marathon', 'link_check') }}
