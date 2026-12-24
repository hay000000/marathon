-- 합친 대회의 형식 맞추기: 공백 정리, 빈 문자열 → null, 종목 표기 통일(순서 유지·중복 제거)
-- 마감일이 시작일보다 앞선 접수 기간은 원본 오타라 어느 쪽이 맞는지 몰라 둘 다 비웁니다
with race as (
    select * from {{ source('marathon', 'race') }}
)

select
    r.race_id,
    r.race_key,
    trim(r.name)                                   as race_name,
    r.race_date,
    r.start_time,
    nullif(trim(r.region), '')                     as region_raw,
    nullif(trim(r.venue), '')                      as venue,
    coalesce(c.courses, '{}'::text[])              as courses,
    case when r.reg_end < r.reg_start then null else r.reg_start end as reg_start,
    case when r.reg_end < r.reg_start then null else r.reg_end   end as reg_end,
    nullif(trim(r.organizer), '')                  as organizer,
    case when r.official_url ~ '^https?://' then r.official_url end as official_url,
    nullif(trim(r.country), '')                    as country_code,
    r.race_month,
    r.verified,
    r.major,
    nullif(trim(r.note), '')                       as note,
    r.sources,
    r.source_urls,
    -- 손으로 정리한 목록이 적어 둔 출처, 그리고 수집한 사이트 중 첫 페이지
    r.source_urls[array_position(r.sources, 'manual')] as manual_url,
    (select u from unnest(r.sources, r.source_urls) as t (s, u) where s <> 'manual' limit 1) as collected_url,
    r.updated_at
from race r
left join lateral (
    select array_agg(course order by first_pos) as courses
    from (
        select {{ normalize_course('u.c') }} as course, min(u.ord) as first_pos
        from unnest(r.courses) with ordinality as u (c, ord)
        group by 1
    ) x
    where course is not null
) c on true
