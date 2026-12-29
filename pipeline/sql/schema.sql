-- 마라톤 대회 수집 스키마. 여러 번 실행해도 안전합니다.
create schema if not exists marathon;

-- 사이트별 원본: 한 사이트의 한 대회가 한 행
create table if not exists marathon.source_race (
    source        text        not null,             -- runpick, runningwikii
    source_id     text        not null,             -- 사이트 안에서의 대회 id (주소 slug 등)
    source_url    text        not null,
    name          text        not null,
    race_date     date,
    start_time    time,
    region        text,                             -- 서울, 경기 ...
    venue         text,
    courses       text[]      not null default '{}',-- 풀, 하프, 10K, 5K ...
    reg_start     date,
    reg_end       date,
    organizer     text,
    official_url  text,                             -- 공식 홈페이지 / 신청 페이지
    raw           jsonb       not null,             -- 파싱 전 값 (디버깅용)
    first_seen_at timestamptz not null default now(),
    last_seen_at  timestamptz not null default now(),
    primary key (source, source_id)
);

-- 사이트를 합친 대회: 날짜 + 정규화한 이름으로 묶음
create table if not exists marathon.race (
    race_key      text        primary key,          -- 2027-03-21|서울마라톤
    name          text        not null,
    race_date     date,
    start_time    time,
    region        text,
    venue         text,
    courses       text[]      not null default '{}',
    reg_start     date,
    reg_end       date,
    organizer     text,
    official_url  text,
    sources       text[]      not null default '{}',
    source_urls   text[]      not null default '{}',
    updated_at    timestamptz not null default now()
);
create index if not exists race_date_idx on marathon.race (race_date);
-- 화면·API가 쓰는 대회 id (race_key의 sha1 앞 10자리, 매번 같음)
alter table marathon.race add column if not exists race_id text;
-- 손으로 정리한 대회(manual)에서 오는 값
alter table marathon.race add column if not exists country    text;
alter table marathon.race add column if not exists race_month int;
alter table marathon.race add column if not exists verified   boolean not null default false;
alter table marathon.race add column if not exists major      boolean not null default false;
alter table marathon.race add column if not exists note       text;

-- 공식 사이트 링크가 실제로 열리는지
create table if not exists marathon.link_check (
    url         text        primary key,
    ok          boolean     not null,
    status_code int,
    final_url   text,
    error       text,
    checked_at  timestamptz not null default now()
);

-- 수집 실행 기록
create table if not exists marathon.collect_run (
    id          bigserial   primary key,
    run_id      text        not null,               -- Airflow run_id
    source      text        not null,
    pages       int         not null default 0,     -- 받은 페이지 수
    parsed      int         not null default 0,     -- 대회로 읽힌 수
    failed      int         not null default 0,     -- 받기·읽기 실패 수
    started_at  timestamptz not null,
    finished_at timestamptz not null default now()
);
-- check_collection의 판단
alter table marathon.collect_run add column if not exists check_status text;
alter table marathon.collect_run add column if not exists check_note   text;

-- 설명 (DBeaver 등에서 보임)
comment on schema marathon is '마라톤 대회 수집 데이터 (Airflow DAG marathon_collect가 매일 갱신)';

comment on table  marathon.source_race is '사이트별 원본 대회 정보. 한 사이트의 한 대회가 한 행';
comment on column marathon.source_race.source        is '수집한 사이트 (runpick: 런픽, runningwikii: 러닝위키, manual: 손으로 정리한 목록)';
comment on column marathon.source_race.source_id     is '사이트 안에서의 대회 id (주소 끝부분)';
comment on column marathon.source_race.source_url    is '대회 정보를 읽은 페이지 주소';
comment on column marathon.source_race.name          is '대회명 (사이트 표기 그대로)';
comment on column marathon.source_race.race_date     is '대회일';
comment on column marathon.source_race.start_time    is '출발 시각';
comment on column marathon.source_race.region        is '지역 (서울, 경기 ... / 해외는 비어 있을 수 있음)';
comment on column marathon.source_race.venue         is '장소 (출발·도착지)';
comment on column marathon.source_race.courses       is '종목 (풀, 하프, 10K, 5K ...)';
comment on column marathon.source_race.reg_start     is '접수 시작일';
comment on column marathon.source_race.reg_end       is '접수 마감일 (미공표면 비어 있음)';
comment on column marathon.source_race.organizer     is '주최·주관';
comment on column marathon.source_race.official_url  is '공식 홈페이지 또는 신청 페이지';
comment on column marathon.source_race.raw           is '파싱 전 원본 값 (디버깅용)';
comment on column marathon.source_race.first_seen_at is '처음 수집한 시각';
comment on column marathon.source_race.last_seen_at  is '마지막으로 수집한 시각';

comment on table  marathon.race is '사이트를 합친 대회. 날짜와 이름으로 같은 대회를 묶고, 값이 겹치면 손으로 정리한 값 → 런픽 → 러닝위키 순으로 우선';
comment on column marathon.race.race_key     is '묶음 키: 대회일|정규화한 대회명';
comment on column marathon.race.race_id      is '대회 id: 손으로 정리한 대회는 그 id, 아니면 r- + race_key의 sha1 앞 10자리 (화면 별표·API가 씀)';
comment on column marathon.race.country      is '나라 코드 (손으로 정리한 대회만. 수집한 대회는 비어 있음)';
comment on column marathon.race.race_month   is '대회 월 (대회일이 미정이어도 월을 알면 있음)';
comment on column marathon.race.verified     is '사람이 공식 사이트에서 날짜를 확인했는지';
comment on column marathon.race.major        is '세계 메이저 마라톤인지';
comment on column marathon.race.note         is '메모 (예: 공식 발표 전 예상 일정)';
comment on column marathon.race.name         is '대회명';
comment on column marathon.race.race_date    is '대회일';
comment on column marathon.race.start_time   is '출발 시각';
comment on column marathon.race.region       is '지역';
comment on column marathon.race.venue        is '장소';
comment on column marathon.race.courses      is '종목 (사이트별 종목을 합친 것)';
comment on column marathon.race.reg_start    is '접수 시작일';
comment on column marathon.race.reg_end      is '접수 마감일';
comment on column marathon.race.organizer    is '주최·주관';
comment on column marathon.race.official_url is '공식 홈페이지 또는 신청 페이지';
comment on column marathon.race.sources      is '이 대회가 실린 사이트 목록';
comment on column marathon.race.source_urls  is '사이트별 출처 페이지 주소';
comment on column marathon.race.updated_at   is '마지막으로 합친 시각';

comment on table  marathon.link_check is '공식 링크가 실제로 열리는지 확인한 결과';
comment on column marathon.link_check.url         is '확인한 공식 링크';
comment on column marathon.link_check.ok          is '열림 여부 (상태 코드 400 미만이면 true)';
comment on column marathon.link_check.status_code is 'HTTP 상태 코드 (999는 사이트가 자동 접속을 막은 것)';
comment on column marathon.link_check.final_url   is '리다이렉트 후 최종 주소';
comment on column marathon.link_check.error       is '연결 실패 사유 (SSL 오류, 시간 초과 등)';
comment on column marathon.link_check.checked_at  is '확인한 시각';

comment on table  marathon.collect_run is '수집 실행 기록 (사이트별 한 행)';
comment on column marathon.collect_run.id          is '일련번호';
comment on column marathon.collect_run.run_id      is 'Airflow 실행 id';
comment on column marathon.collect_run.source      is '수집한 사이트';
comment on column marathon.collect_run.pages       is '받은 페이지 수';
comment on column marathon.collect_run.parsed      is '대회로 읽힌 수';
comment on column marathon.collect_run.failed      is '받기·읽기에 실패한 수';
comment on column marathon.collect_run.started_at  is '시작 시각';
comment on column marathon.collect_run.finished_at is '끝난 시각';
comment on column marathon.collect_run.check_status is '평소와 비교한 판단 (ok, alert, ignored: 사람이 비교 기준에서 뺀 실행, 비어 있음: 판단 전)';
comment on column marathon.collect_run.check_note  is '이상으로 판단한 이유';
