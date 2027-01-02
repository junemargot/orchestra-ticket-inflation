-- 공연 명부: 한 행 = 해외 공연 하나
SELECT DISTINCT
  mt20id,
  prfnm,
  prfpdfrom,
  fcltynm,
  area,
  is_ensemble,
  canonical_name
FROM {{ source('orchestra', 'foreign_prices') }}