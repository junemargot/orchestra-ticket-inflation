-- 좌석 가격표: 한 행 = 해외 공연의 좌석 등급 하나
SELECT
  mt20id,
  seat,
  price,
  real_price
FROM {{ source('orchestra', 'foreign_prices') }}