-- 캘린더 화면과 API가 읽는 대회 목록 (vars.year 의 대회만)
{{ config(indexes=[{'columns': ['race_date']}, {'columns': ['race_id'], 'unique': True}]) }}

with race as (
    select * from {{ ref('stg_race') }}
    where extract(year from race_date) = {{ var('year') }}
),

link as (
    select * from {{ ref('stg_link_check') }}
),

resolved as (
    select
        race.*,
        -- 사이트가 준 지역이 국내 지역이면 그대로, 아니면 대회명·장소 글에서 찾기 (못 찾으면 해외)
        coalesce(
            case when race.region_raw in ({{ region_list(['기타']) }}) then race.region_raw end,
            {{ region_from_text("race.race_name || ' ' || coalesce(race.venue, '')") }}
        )                                   as region_kr,
        coalesce(link.link_ok, false)       as official_url_ok
    from race
    left join link on link.url = race.official_url
)

select
    race_id,
    race_key,
    race_name                                         as name,
    race_date,
    extract(month from race_date)::int                as race_month,
    start_time,
    case when region_kr is not null then 'KR' else 'INT' end as country,
    coalesce(region_kr, '해외')                       as region,
    coalesce(venue, region_kr)                        as city,
    courses,
    '풀'   = any(courses)                             as has_full,
    '하프' = any(courses)                             as has_half,
    '10K'  = any(courses)                             as has_10k,
    '5K'   = any(courses)                             as has_5k,
    reg_start,
    reg_end,
    case
        when reg_end   is not null and current_date > reg_end   then 'closed'
        when reg_start is not null and current_date < reg_start then 'upcoming'
        when reg_start is not null                              then 'open'
        else 'unknown'
    end                                               as reg_status,
    organizer,
    official_url,
    official_url_ok,
    -- 사람이 누를 링크: 열리는 공식 링크, 아니면 수집한 페이지
    case when official_url_ok then official_url else source_urls[1] end as link_url,
    sources,
    source_urls,
    cardinality(sources)                              as source_count,
    now()                                             as built_at
from resolved
