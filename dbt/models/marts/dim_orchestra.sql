-- 해외 악단 명부: 한 행 = 악단 하나
SELECT canonical_name, country, currency
FROM {{ source('orchestra', 'orchestra_map') }}
WHERE is_foreign = 'Y'
  AND canonical_name IS NOT NULL

UNION

SELECT canonical_name, country, currency
FROM {{ source('orchestra', 'performance_override') }}