# 데이터 사전

## KOPIS (공연예술통합전산망)
- 키: `KOPIS_API_KEY` ✅ 2026-12-16 새로 발급, 동작 확인
- 기본 주소: `http://www.kopis.or.kr/openApi/restful`
- 주의: 파이썬 기본 User-Agent는 방화벽에 막힘 → 브라우저 UA 지정
- 클래식 장르 코드: `CCCA` (서양음악)
- 목록 필드: mt20id, prfnm, prfpdfrom, prfpdto, fcltynm, poster, area(시도), genrenm, openrun, prfstate
- 상세 주요 필드: pcseguidance(가격 텍스트), prfcast(출연진), visit(해외 아티스트 포함 여부, 해외 악단 여부 아님), mt10id(공연시설), prfage(관람 가능 연령), sty(프로그램), dtguidance(공연 시간)
- 자세한 탐색 결과: `docs/phase0.md`

## ECOS (한국은행) — 환율, H2
- 키: `ECOS_API_KEY` ✅ 2026-12-15 동작 확인
- 요청 형식: `https://ecos.bok.or.kr/api/StatisticSearch/{KEY}/json/kr/{시작}/{끝}/731Y004/M/{YYYYMM}/{YYYYMM}/{항목코드}`
- 통계표 `731Y004`: 주요국 통화의 대원화환율 (월)
- 항목코드1: `0000001` 원/미국달러, `0000003` 원/유로
- 항목코드2: `0000100` 평균자료, `0000200` 말일자료 → **평균자료를 쓴다**
- 예: 2024-01 원/유로 평균 1444.12

## KOSIS (통계청) — 소비자물가지수, H1
- 키: `KOSIS_API_KEY` ✅ 2026-12-15 동작 확인
- 요청 주소: `https://kosis.kr/openapi/Param/statisticsParameterData.do`
- 파라미터: `method=getList, orgId=101, tblId=DT_1M25003, itmId=T, objL1=T10, prdSe=M, format=json, jsonVD=Y`
- 통계표 `DT_1M25003`: 소비자물가지수(2025=100)
- `itmId=T` 총지수, `objL1=T10` 전국 (`T11` 서울 …)
- 주의: `objL1=0+` 같은 잘못된 코드는 `err 21 잘못된 요청 변수`
- 예: 2024-01 전국 97.054
