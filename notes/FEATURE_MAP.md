# 기능–코드–테스트 매핑

한 행 = 기능 하나. 수정한 파일이 「코드」 칸에 있으면 그 기능의 「테스트」를 먼저 실행한다. 「공용」이 붙은 파일이거나 매핑에 없는 파일이면 전체를 실행한다. 끝에는 늘 `check.py all`을 돌린다.
ID 규칙은 `CLAUDE.md` 「이름 규칙」, 선별 · 유지 규칙은 「공통 규칙」을 따른다. 「테스트」 칸은 `테스트 ID → 테스트 이름`이고, 비어 있는 행은 아직 테스트를 만들기 전인 기능이다. 「검증 기준」 번호는 `harness/CONTRACT-N.md`의 번호다.
ID 검사는 `catalog/tests/test_2_ids.py` · `reservations/tests/test_3_ids.py`가 한다(공통 로직 `catalog/tests/ids.py`). 이 파일에서 한 행의 칸을 나누는 `|`는 칸 사이에만 쓴다.

## 문제 1 — 상품 목록 (`catalog/tests/test_1_features.py` · `test_1_problem.py`)

| 기능 ID | 기능 | 코드 | 테스트 | 검증 기준 |
|---|---|---|---|---|
| F-CATALOG-001 | 판매 중인 상품만 목록에 보인다 | `catalog/views.py:product_list` | `T-CATALOG-001-FUNC-001` → `test_r1_only_active_products_listed` | R1 |
| F-CATALOG-002 | 종류 순서 · 상품명 가나다순으로 나열한다 | `catalog/views.py:product_list` | `T-CATALOG-002-FUNC-001` → `test_r2_order_by_category_then_name` | R2 |
| F-CATALOG-003 | 주요 재료는 3개까지, 더 있으면 「외 N개」 | `catalog/models.py:Product.ingredient_names` | `T-CATALOG-003-FUNC-001` → `test_r3_ingredients_three_shown_without_more` · `T-CATALOG-003-FUNC-002` → `test_r3_ingredients_four_shows_three_and_one_more` · `T-CATALOG-003-FUNC-003` → `test_r3_ingredients_sorted_by_name_not_insertion` | R3 |
| F-CATALOG-004 | 영업 매장 재고만 더하고 0이면 「품절」 | `catalog/models.py:Product.stock_total` · `catalog/views.py:product_list` | `T-CATALOG-004-FUNC-001` → `test_r4_stock_sums_open_stores_only` · `T-CATALOG-004-FUNC-002` → `test_r4_stock_not_inflated_by_reviews` · `T-CATALOG-004-FUNC-003` → `test_r4_closed_store_only_is_soldout` · `T-CATALOG-004-FUNC-004` → `test_r4_stock_zero_soldout_and_one_boundary` | R4 |
| F-CATALOG-005 | 별점은 숨김 리뷰를 뺀 평균과 리뷰 수 | `catalog/models.py:Product.rating_summary` | `T-CATALOG-005-FUNC-001` → `test_r5_rating_excludes_hidden_and_rounds_half_up` · `T-CATALOG-005-FUNC-002` → `test_r5_rating_none_when_no_visible_review` · `T-CATALOG-005-FUNC-003` → `test_r5_rating_single_review` | R5 |
| F-CATALOG-006 | 상품명을 누르면 상세 화면으로 간다 | `templates/catalog/product_list.html:19` | `T-CATALOG-006-FUNC-001` → `test_r6_name_links_to_detail` | R6 |
| F-CATALOG-007 | 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다 | `catalog/views.py:product_list` | `T-CATALOG-007-FUNC-001` → `test_r7_stock_change_visible_on_next_request` · `T-CATALOG-007-FUNC-002` → `test_r7_review_change_visible_on_next_request` | R7 |
| F-CATALOG-008 | 상세의 별점도 목록과 같게 보인다 | `catalog/models.py:Product.rating_summary` · `templates/catalog/product_detail.html:21` | `T-CATALOG-008-FUNC-001` → `test_r8_detail_rating_matches_rule` | R8 |
| F-CATALOG-009 | 종류 칸에 종류 이름이 보인다 | `catalog/views.py:product_list` | `T-CATALOG-009-FUNC-001` → `test_r9_category_column_shows_name` | R9 |
| F-CATALOG-010 | 종류를 고르면 그 종류만 보이고 개수도 그렇다 | `catalog/views.py:product_list` | `T-CATALOG-010-FUNC-001` → `test_r10_category_filter_and_count` | R10 |
| F-CATALOG-011 | 목록을 여는 쿼리 수가 상품 수와 무관하다(재현) | `catalog/views.py:product_list` · `catalog/models.py:Product` | `T-CATALOG-011-REG-001` → `test_g1_query_count_independent_of_product_count` | G1 |

## 문제 3 — 픽업 예약 (`reservations/tests/test_3_features.py` · `test_3_problem.py`)

수정할 코드는 `reservations/views.py:reservation_new` 한 곳이고, 아래 기능은 모두 그 함수의 판단 사슬(47-70줄)과 저장(78-84줄)을 지난다. 「예약 현황」 표(`reservations/status.py`)의 기능은 지킬지 정한 뒤 ID를 붙인다(아직 없다).

| 기능 ID | 기능 | 코드 | 테스트 | 검증 기준 |
|---|---|---|---|---|
| F-PICKUP-001 | 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 | `reservations/views.py:reservation_new` | `T-PICKUP-001-FUNC-001` → `test_ok_valid_reservation_saved_with_notification` · `T-PICKUP-001-FUNC-002` → `test_ok_rejected_reservation_saves_nothing` | OK |
| F-PICKUP-002 | 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 | `reservations/views.py:reservation_new` | `T-PICKUP-002-FUNC-001` → `test_rp2_pickup_time_within_hours_until_30_minutes_before_close` | RP2 |
| F-PICKUP-003 | 픽업은 지금부터 2시간 뒤부터 받는다 | `reservations/views.py:reservation_new` | `T-PICKUP-003-FUNC-001` → `test_rp3_pickup_two_hours_from_now` | RP3 |
| F-PICKUP-004 | 픽업 날짜는 오늘부터 7일 이내만 받는다 | `reservations/views.py:reservation_new` | `T-PICKUP-004-FUNC-001` → `test_rp4_pickup_within_seven_days` | RP4 |
| F-PICKUP-005 | 한 번에 1~10개만 받는다 | `reservations/views.py:reservation_new` | `T-PICKUP-005-FUNC-001` → `test_rp5_quantity_one_to_ten` | RP5 |
| F-PICKUP-006 | 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 | `reservations/views.py:reservation_new` | `T-PICKUP-006-FUNC-001` → `test_rp6_same_time_over_limit` · `T-PICKUP-006-FUNC-002` → `test_rp6_same_time_exact_limit_accepted` · `T-PICKUP-006-FUNC-003` → `test_rp6_full_day_says_zero_left` | RP6 |
| F-PICKUP-007 | 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 | `reservations/views.py:reservation_new` | `T-PICKUP-007-FUNC-001` → `test_prio_only_highest_priority_message_shown` | PRIO |
| F-PICKUP-008 | 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다(재현) | `reservations/views.py:reservation_new` | `T-PICKUP-008-REG-001` → `test_c1_closed_monday_rejected` · `T-PICKUP-008-REG-002` → `test_c1_non_closed_sunday_accepted` · `T-PICKUP-008-REG-003` → `test_c1_closed_day_message_comes_before_opening_hours` · `T-PICKUP-008-REG-004` → `test_c1_other_store_follows_its_own_closed_weekday` | C1 |
| F-PICKUP-009 | 하루 한도는 시각이 달라도 그날 합계로 센다(재현) | `reservations/views.py:reservation_new` | `T-PICKUP-009-REG-001` → `test_c2_limit_counts_whole_day` · `T-PICKUP-009-REG-002` → `test_c2_other_day_reservations_not_counted` · `T-PICKUP-009-REG-003` → `test_c2_limit_day_follows_seoul_date` | C2 |

## 문제 2 — 회원가 (`catalog/tests/test_2_features.py` · `test_2_problem.py`)

| 기능 ID | 기능 | 코드 | 테스트 | 검증 기준 |
|---|---|---|---|---|
| F-PRICING-001 | 일반 등급에는 모든 화면에서 정가가 보인다 | `catalog/pricing.py:member_price` · `catalog/shop_views.py:product_detail` · `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` · `catalog/templatetags/member.py:member_price` | `T-PRICING-001-FUNC-001` → `test_p1_basic_tier_sees_list_price_everywhere` · `T-PRICING-001-FUNC-002` → `test_p1_same_product_gold_sees_member_price` | P1 |
| F-PRICING-002 | 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 | `catalog/pricing.py:member_price` · `catalog/templatetags/member.py:member_price` | `T-PRICING-002-FUNC-001` → `test_p2_gold_price_floors_to_10won` | P2 |
| F-PRICING-003 | 줄 금액은 단가 × 수량, 합계는 줄 금액의 합이다 | `catalog/shop_views.py:cart_view` · `catalog/shop_views.py:order_create` | `T-PRICING-003-FUNC-001` → `test_p3_line_total_is_unit_times_quantity` · `T-PRICING-003-FUNC-002` → `test_p3_gold_order_total_sums_lines` | P3 |
| F-PRICING-004 | 헤더 배너의 할인율은 실제 할인율과 같다 | **공용** `templates/partials/header_extra.html`(모든 화면) · **공용** `catalog/context_processors.py:member`(모든 화면) | `T-PRICING-004-FUNC-001` → `test_p4_banner_shows_applied_rate` | P4 |
| F-PRICING-005 | 장바구니 단가도 상세 회원가와 같다(재현) | `catalog/pricing.py:member_price` · `catalog/shop_views.py:cart_view` | `T-PRICING-005-REG-001` → `test_c1_cart_unit_equals_detail_price` | C1 |
| F-PRICING-006 | 할인율 설정만 바꾸면 다섯 화면이 따라간다(재현) | `catalog/pricing.py:discount_rate` · `catalog/shop_views.py` · `templates/partials/header_extra.html` | `T-PRICING-006-REG-001` → `test_g1_all_five_screens_follow_setting` | G1 |
| F-PRICING-007 | 할인율은 설정 한 곳에서만 읽고 숫자를 적지 않는다(재현) | `catalog/pricing.py:discount_rate` · `catalog/shop_views.py` · `templates/partials/header_extra.html` | `T-PRICING-007-REG-001` → `test_g2_single_setting_read_and_no_hardcoded_rate` | G2 |
