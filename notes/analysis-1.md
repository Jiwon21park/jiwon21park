# 문제 1 원인 분석 — 상품 목록이 상품 수에 비례해 느려진다

고치지 않고 코드를 읽어 정했다. 근거는 `docs/request-1.md` · `docs/rules-1.md` · `notes/problems.md` · `harness/CONTRACT-1.md` 「재현」 · 직접 연 코드다.

## 1. 왜 느린가

요청을 따라간 길: `/products/` → `bakery/urls.py:4`(`catalog.urls` 포함) → `catalog/urls.py:9` → `catalog/views.py:27 product_list` → `templates/catalog/product_list.html` → `catalog/models.py`의 `Product` 속성.

| 어디 | 무엇을 하나 | 쿼리 |
|---|---|---|
| `views.py:29` | `Product.objects.filter(is_active=True).order_by(...)` — 종류 · 재료 · 재고 · 리뷰를 미리 불러오지 않는다 | 1 (전체) |
| `views.py:37` `category_nav()` | 종류 필터의 종류별 판매 상품 수 | 1 (전체) |
| `product_list.html:20` `product.category.name` | 상품마다 종류를 새로 읽는다 | 상품당 1 |
| `product_list.html:23` → `models.py:54` `ingredient_names` | `self.ingredients.order_by("name")` | 상품당 1 |
| `product_list.html:24` → `models.py:62` `stock_total` | `self.stocks.filter(store__is_open=True).aggregate(...)` | 상품당 1 |
| `product_list.html:27` 두 번 → `models.py:68` `rating_summary` | `self.reviews.filter(...).aggregate(...)` — 템플릿이 속성을 두 번 읽어 두 번 계산한다 | 상품당 2 |

- 계산: 전체 목록은 상품 N개 → 5N + 2, 종류를 고른 목록은 5N + 3(종류 조회 1개가 더 든다). 아래 「맞춰 보기」 참고.
- 헤더의 `{{ products|length }}`(`product_list.html:5`)는 쿼리셋을 한 번 불러와 캐시하므로, 뒤의 `{% for %}`는 목록 쿼리를 다시 보내지 않는다.

### 맞춰 보기 — 읽은 대로 계산한 쿼리 수 vs 잰 숫자

| 화면 | 상품 수 | 읽은 대로 계산 | 잰 쿼리 수 |
|---|---|---|---|
| 케이크 | 20 | 5 × 20 + 2 + 1(종류 조회 `views.py:33`) = 103 | 103 |
| 식빵·하드빵 | 120 | 5 × 120 + 2 + 1 = 603 | 603 |
| 전체 | 600 | 5 × 600 + 2 = 3,002 | 3,002 |

- 세 화면 모두 잰 값과 정확히 같다. 종류를 고를 때만 `get_object_or_404(Category, slug=slug)`(`views.py:33`)가 1개 더 나간다.
- 정리: 전체 = 5N + 2, 종류 선택 = 5N + 3. 상품 수에 비례하는 부분은 상품마다 5번(종류 · 재료 · 재고 · 별점 ×2)이다.
- 왜 `prefetch`를 못 쓰고 그대로 두면 안 되나: 세 속성이 `.order_by()` · `.filter()` · `.aggregate()`를 호출한다. 이런 호출은 미리 불러온 값(prefetch 캐시)을 쓰지 않고 항상 새로 DB에 묻는다. 그래서 뷰만 고쳐서는 재료 · 재고 · 별점이 안 줄어든다.

## 2. 어떻게 고치나 — 두 방법 비교

| | 방법 A (추천) | 방법 B |
|---|---|---|
| 내용 | 뷰에서 `select_related("category")` + `prefetch_related`(재료, 재고+매장, 리뷰)로 한꺼번에 불러오고, `models.py`의 세 속성을 미리 불러온 값(`.all()`)에서 파이썬으로 계산하게 바꾼다(규칙은 그대로) | 뷰에서 `annotate`로 재고 합계 · 리뷰 합계 · 리뷰 수를 계산하고, 템플릿이 속성 대신 그 값을 쓰게 한다 |
| 바꾸는 파일 | 2개: `catalog/models.py` · `catalog/views.py` | 3개 이상: `views.py` · `product_list.html` · 별점 형식 때문에 `models.py`도 |
| 쿼리 수 | 5개(목록 · 재료 · 재고 · 리뷰 · 종류 필터), 종류를 고르면 +1. 상품 수와 무관 | 재료 때문에 `prefetch`가 따로 필요, 합계 쿼리는 1~3개 |
| 화면 값 | 템플릿 그대로라 같다. 규칙 계산은 기존 식 그대로(R5의 `ROUND_HALF_UP`) | 템플릿이 바뀌고 별점 글자 만드는 코드가 뷰 · 모델 두 곳에 생긴다 |
| 위험 | 재료 정렬을 DB 대신 파이썬으로 한다(둘 다 문자 코드 순이라 한글 가나다순은 같다고 본다 — 추측, 테스트로 확인) | 재고 · 리뷰를 한 쿼리에서 같이 join하면 합이 중복으로 부풀어 R4 · R5가 틀린다(`Subquery`로 피해야 함) |
| 제약 | 제약 1(페이지 나누기 금지) · 제약 2(저장 금지) 지킴 — 요청마다 새로 불러온다(R7) | 같음 |

추천: **방법 A**. 화면 글자 · 템플릿이 그대로이고 바꾸는 파일이 적다. 상세 화면은 `rating_summary`가 미리 불러온 값이 없으면 `.all()`로 지금처럼 한 번 묻기만 하므로 값이 같다.

고칠 때 지킬 점(수정 스킬용 메모):
- 세 속성은 `self.<관계>.all()`로 읽어야 미리 불러온 값을 쓴다. 미리 불러오지 않은 곳(상세 화면)에서도 같은 값이 나와야 한다.
- 재고는 `stock.store.is_open`으로 거르므로 재고를 불러올 때 매장도 함께 불러온다(`Prefetch("stocks", queryset=Stock.objects.select_related("store"))`).
- 리뷰는 `is_hidden=False`만 센다(R5), 반올림은 `ROUND_HALF_UP` 그대로(규칙 문서: `round()` 금지).
- 한 번 불러온 값을 요청 사이에 재사용하지 않는다(제약 2 · R7).

## 3. 영향 범위

바꿀 코드: `catalog/models.py:51-72`(`ingredient_names` · `stock_total` · `rating_summary`) · `catalog/views.py:27-40`(`product_list`).

| 바꿀 코드 | 이 코드를 쓰는 곳 | 영향을 받는 기능 |
|---|---|---|
| `Product.ingredient_names` | `product_list.html:23`만(검색 결과 전체에서 다른 곳 없음) | 목록의 주요 재료 칸 (R3) |
| `Product.stock_total` | `product_list.html:24`만 | 목록의 재고 칸 (R4) |
| `Product.rating_summary` | `product_list.html:27` · `product_detail.html:21` | 목록의 별점 칸 (R5) · **상세의 리뷰 머리 별점 (R5)** |
| `views.product_list` | `catalog/urls.py:9` → `/products/` | R1 판매 중만 · R2 순서 · 종류 칸 · 종류 선택 목록과 「N개」 · R6 링크 · R7 즉시 반영 |

- 함께 영향받는 화면: **상품 상세** — 별점 한 곳. 나머지(홈 · 장바구니 · 주문 · 예약)는 이 코드를 쓰지 않는다(검색: `ingredient_names` · `stock_total` · `rating_summary`가 `catalog/`와 `templates/`에서만 나옴).
- 영향이 없는 것: 목록의 회원가 칸(`product_list.html:22`은 `price`와 `member_price` 필터만 쓴다), 종류 필터 개수(`category_nav`는 바꾸지 않는다), 홈(`home`은 `category_nav`만 쓴다).
- **지킬 기능 체크리스트(`notes/keep-1.md`)에 없는 기능**: 지금 `keep-1.md`에는 예시 한 줄(재고 「품절」)뿐이다. 위 영향을 받는 기능 전부(R1 · R2 · R3 · R4 · R5 · R6 · R7, 종류 칸, 종류 선택 목록, 상세의 별점)를 ★로 옮겨 적고 정답 데이터셋을 붙여야 한다. 테스트로 지킨다.

## 4. 건드리지 않을 것

- 템플릿(`product_list.html` · `product_detail.html`), `shop_views.py`, `context_processors.py`, `templatetags/`, `reservations/`.
- seed · `bakery/diagnostics.py` · 테스트 · `harness/`의 `.py` · `docs/`.
- 페이지 나누기, 결과 저장(캐시) — 제약 1 · 2.

## 5. 아직 확인하지 못한 것(추측)

- 재료 가나다순을 DB 정렬에서 파이썬 정렬로 옮겼을 때 결과가 같은지는 코드만 읽고 판단했다. 데이터에 한글 재료만 있으면 같다고 본다. 테스트로 확인한다.
- 수정 후 쿼리 수 5개는 코드로 센 값이다. 고친 뒤 `check.py 1 --label after`로 잰다.
