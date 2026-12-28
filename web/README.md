# 마라톤 대회 화면 (Next.js)

`api/`(FastAPI)의 대회 데이터를 보여 주는 화면입니다. 데이터 형식은 `api/README.md`를 봅니다.

```bash
npm install
npm run dev    # http://localhost:3000 (API가 http://localhost:8000 에 떠 있어야 합니다)
npm test       # 접수 상태·필터 계산 테스트
npm run lint
npm run build
```

API 주소가 다르면 환경 변수 `MARATHON_API_URL`로 바꿉니다.

- `src/lib/races.ts`: 데이터 형식, 접수 상태와 필터 계산 (접수 상태는 한국 시간 오늘 기준으로 다시 계산)
- `src/lib/api.ts`: API 호출 (서버에서만)
- `src/app/races/[id]/`: 대회 상세 화면
- `src/components/races/`: 대회 찾기 화면 (목록·달력, 주소에 `view=calendar`가 있으면 달력)
- `src/components/ui/`: shadcn/ui
