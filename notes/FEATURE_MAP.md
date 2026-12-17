# 기능–코드–테스트 매핑

한 행 = 기능 하나. 수정한 파일이 「코드」 칸에 있으면 그 기능의 「테스트」를 먼저 실행한다. 「공용」이면 전체를 실행한다.
문제 3의 기능은 아직 없다(문제 3은 이 매핑에 아직 넣지 않았다). 번호(P1 · R4 …)는 검증 기준(`harness/CONTRACT-N.md`)의 번호다.

## 문제 1 — 상품 목록 (`catalog/tests/test_1_features.py` · `test_1_problem.py`)

| 기능 ID | 기능 | 코드 | 테스트 |
|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 (R1) | `catalog/views.py:product_list` | `test_r1_only_active_products_listed` |
| F-CATALOG-002 | 종류 순서 · 상품명 가나다순으로 나열한다 (R2) | `catalog/views.py:product_list` | `test_r2_order_by_category_then_name` |
| F-CATALOG-003 | 주요 재료 3개까지, 더 있으면 「외 N개」 (R3) | `catalog/models.py:Product.ingredient_names` | `test_r3_*` 3개 |
| F-CATALOG-004 | 영업 매장 재고만 더하고 0이면 「품절」 (R4) | `catalog/models.py:Product.stock_total` · `catalog/views.py` | `test_r4_*` 4개 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수 (R5) | `catalog/models.py:Product.rating_summary` | `test_r5_*` 3개 |
| F-CATALOG-006 | 상품명을 누르면 상세 화면으로 간다 (R6) | `templates/catalog/product_list.html:19` | `test_r6_name_links_to_detail` |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 (R7) | `catalog/views.py:product_list` | `test_r7_*` 2개 |
| F-CATALOG-008 | 상세의 별점도 목록과 같게 보인다 (R8) | `catalog/models.py:Product.rating_summary` · `templates/catalog/product_detail.html:21` | `test_r8_detail_rating_matches_rule` |
| F-CATALOG-009 | 종류 칸에 종류 이름이 보인다 (R9) | `catalog/views.py:product_list` | `test_r9_category_column_shows_name` |
| F-CATALOG-010 | 종류를 고르면 그 종류만 보이고 개수도 그렇다 (R10) | `catalog/views.py:product_list` | `test_r10_category_filter_and_count` |
| F-CATALOG-011 | 목록을 여는 쿼리 수가 상품 수와 무관하다 (G1, 재현) | `catalog/views.py` · `catalog/models.py` | `test_g1_query_count_independent_of_product_count` |

## 문제 2 — 회원가 (`catalog/tests/test_2_features.py` · `test_2_problem.py`)

| 기능 ID | 기능 | 코드 | 테스트 |
|---|---|---|---|
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 (P1) | `catalog/shop_views.py:cart_view` · `order_create` · `product_detail` · `catalog/templatetags/member.py` | `test_p1_basic_tier_sees_list_price_everywhere` · `test_p1_same_product_gold_sees_member_price` |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) | `catalog/shop_views.py` · `catalog/templatetags/member.py` | `test_p2_gold_price_floors_to_10won` |
| F-PRICING-003 | 줄 금액은 단가 × 수량, 합계는 줄 금액의 합이다 (P3) | `catalog/shop_views.py:cart_view` · `order_create` | `test_p3_line_total_is_unit_times_quantity` · `test_p3_gold_order_total_sums_lines` |
| F-PRICING-004 | 헤더 배너의 할인율은 실제 할인율과 같다 (P4) | **공용** `templates/partials/header_extra.html`(모든 화면) · `catalog/context_processors.py` | `test_p4_banner_shows_applied_rate` |
| F-PRICING-005 | 장바구니 단가도 상세 회원가와 같다 (C1, 재현) | `catalog/shop_views.py:cart_view` | `test_c1_cart_unit_equals_detail_price` |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 따라간다 (G1, 재현) | `catalog/pricing.py`(새 파일) · `catalog/shop_views.py` · `header_extra.html` | `test_g1_all_five_screens_follow_setting` |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고 숫자를 적지 않는다 (G2, 재현) | `catalog/pricing.py` · `catalog/shop_views.py` · `header_extra.html` | `test_g2_single_setting_read_and_no_hardcoded_rate` |
