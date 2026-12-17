# 문제 1 코드 리뷰 (review-diff)

기준: `baseline-1` 뒤 바뀐 줄(`git diff baseline-1`) · `git status` · `check.py 1` 출력.

## 필수 수정

없음

## 확인한 것

| 구분 | 결과 | 근거 |
|---|---|---|
| 범위 | 지켰다 | 커밋하지 않은 앱 파일 변경은 `catalog/models.py` · `catalog/views.py` 둘뿐이고 검증 기준 「수정 파일」과 같다. 테스트 · `harness/` · `docs/` · 템플릿 · seed · `bakery/diagnostics.py`는 diff에 없다 |
| 기능 | 그대로다 | 영향 범위 10곳 모두 테스트가 있고 회귀 테스트 10개 중 10개 통과. 반올림은 `ROUND_HALF_UP`, 숨김 리뷰는 `is_hidden`, 재고는 `store.is_open`으로 거른다(R3 · R4 · R5) |
| 요청 | 끝냈다 | 재현 테스트 G1 통과(쿼리 수가 상품 수와 무관, 8개 이하). 제약 1(페이지 나누기 금지) · 제약 2(저장 금지) 지킴. R7 테스트 통과 |

## 참고

| 위치 | 내용 | 조치 |
|---|---|---|
| `catalog/models.py:54` `ingredient_names` | 재료 정렬이 DB `order_by("name")`에서 파이썬 `sorted`로 바뀌었다. 한글만 있으면 결과가 같고 R3 테스트 3개도 통과했다. 한글과 영문이 섞인 재료명에서는 순서가 달라질 수도 있다 | 지금은 조치 불필요. 재료명에 영문이 섞이면 확인한다 |
| `catalog/views.py` `prefetch_related("reviews")` | 숨김 리뷰까지 불러온 뒤 `models.py`에서 파이썬으로 거른다. 값은 맞고 쿼리는 늘지 않지만 숨김 리뷰가 아주 많으면 불러오는 양이 늘어난다 | 규칙에는 영향 없음. 모델 속성이 뷰의 조건에 기대지 않게 지금 구조를 유지한다 |
| `catalog/models.py:62` `stock_total` | `stock.store.is_open`이 매장을 미리 불러온 상태를 전제로 한다. 지금은 `product_list`에서만 쓰고 그곳에서 `select_related("store")`를 한다 | 다른 화면에서 `stock_total`을 쓰면 같은 방식으로 미리 불러와야 한다 |
