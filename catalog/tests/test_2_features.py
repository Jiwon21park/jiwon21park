"""문제 2 회귀 테스트 — 회원가의 지킬 기능 (고치기 전후 모두 통과해야 한다).

맞는 금액은 업무 규칙(docs/rules-2.md)으로 계산한 값이다. 화면에 보이는 금액 · 문구로만 확인한다.
테스트 이름은 검증 기준(harness/CONTRACT-2.md)의 번호로 시작한다. 지금 틀린 장바구니 단가는 재현 테스트(test_2_problem)가 맡는다.

화면 5곳(목록 · 상세 · 장바구니 · 주문 · 헤더 배너)은 제공 도구 screen_prices가 따라가며 읽는다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import _text, screen_prices, set_tier

WALNUT = "walnut-campagne"  # 정가 4,350원: 4,350 × 90 ÷ 100 = 3,915 → 10원 미만 버림 3,910원
BUTTER = "butter-bread"  # 정가 5,000원: 4,500원(버릴 끝자리가 없다)
SALT = "salt-bread"  # 정가 2,995원: 일반 등급 정가 그대로(끝자리를 버리면 안 된다)


class MemberPriceFeatureTests(TestCase):
    def setUp(self):
        bread = make_category("식빵·하드빵", "bread", 1)
        make_product("호두 깜빠뉴", bread, price=4350, slug=WALNUT)
        make_product("버터 식빵", bread, price=5000, slug=BUTTER)
        make_product("소금빵", bread, price=2995, slug=SALT)

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-001
    def test_p1_basic_tier_sees_list_price_everywhere(self):
        for slug, quantity, price, line in [(WALNUT, 2, "4,350원", "8,700원"), (SALT, 3, "2,995원", "8,985원")]:  # Given: 일반 등급 · 정가 · 수량
            with self.subTest(slug=slug):
                seen = screen_prices(self.client, slug, quantity=quantity, tier="basic")  # When: 다섯 화면을 따라간다
                self.assertEqual(  # Then: 정가 · 줄 금액이 그대로 보이고 배너는 없다
                    (seen["list"], seen["detail"], seen["cart_unit"], seen["cart_line"], seen["order_unit"], seen["banner"]),
                    (price, price, price, line, price, ""),
                )

    # 기능: 일반 등급에는 모든 화면에서 정가가 보인다 (P1) · F-PRICING-001 · T-PRICING-001-FUNC-002
    def test_p1_same_product_gold_sees_member_price(self):
        seen = screen_prices(self.client, WALNUT, quantity=2, tier="gold")  # Given/When: 같은 상품을 골드 등급으로
        self.assertEqual((seen["list"], seen["detail"]), ("3,910원", "3,910원"))  # Then: 정가가 아니라 회원가가 보인다

    # 기능: 골드 회원가는 정가에서 할인율만큼 깎고 10원 미만을 버린 값이다 (P2) · F-PRICING-002 · T-PRICING-002-FUNC-001
    def test_p2_gold_price_floors_to_10won(self):
        for slug, expected in [(WALNUT, "3,910원"), (BUTTER, "4,500원")]:  # Given: 버릴 끝자리가 있는 정가 · 없는 정가
            with self.subTest(slug=slug):
                seen = screen_prices(self.client, slug, quantity=1, tier="gold")  # When: 골드 등급으로 화면을 연다
                self.assertEqual(  # Then: 목록 · 상세 · 주문의 단가가 같은 값이다
                    (seen["list"], seen["detail"], seen["order_unit"]), (expected, expected, expected)
                )

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-001
    def test_p3_line_total_is_unit_times_quantity(self):
        seen = screen_prices(self.client, SALT, quantity=3, tier="basic")  # Given/When: 일반 등급 2,995원 상품 3개
        self.assertEqual(  # Then: 줄 금액 · 합계가 단가 × 수량이다
            (seen["cart_line"], seen["cart_total"], seen["order_total"]), ("8,985원", "8,985원", "8,985원")
        )

    # 기능: 줄 금액은 단가 × 수량이고, 합계는 줄 금액을 더한 값이다 (P3) · F-PRICING-003 · T-PRICING-003-FUNC-002
    def test_p3_gold_order_total_sums_lines(self):
        seen = screen_prices(self.client, WALNUT, quantity=2, tier="gold")  # Given/When: 골드 회원가 3,910원 상품 2개 주문
        self.assertEqual(seen["order_total"], "7,820원")  # Then: 3,910 × 2
        set_tier(self.client, "gold")  # Given: 3,910원 2개 + 4,500원 1개를 한 주문에 담는다
        self.client.post("/cart/clear/")
        self.client.post(f"/cart/add/{WALNUT}/", {"quantity": 2})
        self.client.post(f"/cart/add/{BUTTER}/", {"quantity": 1})
        page = self.client.post("/order/", follow=True).content.decode("utf-8")  # When: 주문한다
        self.assertEqual(_text(page, "order-total"), "12,320원")  # Then: 7,820 + 4,500

    # 기능: 헤더 배너의 할인율은 실제로 적용하는 할인율과 같다 (P4) · F-PRICING-004 · T-PRICING-004-FUNC-001
    def test_p4_banner_shows_applied_rate(self):
        gold = screen_prices(self.client, WALNUT, quantity=1, tier="gold")  # Given/When: 할인율 10%인 골드 등급
        basic = screen_prices(self.client, WALNUT, quantity=1, tier="basic")  # 일반 등급에는 배너가 없다
        self.assertEqual((gold["banner"], basic["banner"]), ("골드 회원 10% 할인", ""))  # Then
