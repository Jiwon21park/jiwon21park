"""문제 2 재현 테스트 — 골드 회원 금액이 화면마다 다르다 (고치기 전에는 실패가 정상, 고친 뒤 통과).

C1: 장바구니 단가가 상세의 회원가와 같아야 한다. G1: 할인율 설정만 바꾸면 다섯 화면이 따라가야 한다.
G2: 할인율은 설정 한 곳에서만 읽고 화면 코드에 숫자를 적지 않는다. 맞는 값은 업무 규칙으로 계산한 값이다.
"""

from django.test import TestCase, override_settings

from catalog.tests.factories import make_category, make_product
from catalog.tests.pricing_flow import screen_prices
from harness.problems.p2_member_price import describe_follow, follow_report, source_report

WALNUT = "walnut-campagne"  # 정가 4,350원


class MemberPriceProblemTests(TestCase):
    def setUp(self):
        make_product("호두 깜빠뉴", make_category("식빵·하드빵", "bread", 1), price=4350, slug=WALNUT)

    # 기능: 장바구니 단가도 상세 화면의 회원가와 같다 (C1)
    def test_c1_cart_unit_equals_detail_price(self):
        seen = screen_prices(self.client, WALNUT, quantity=2, tier="gold")  # Given/When: 골드 · 호두 깜빠뉴 2개
        self.assertEqual(
            (seen["cart_unit"], seen["detail"], seen["cart_total"], seen["order_total"]),
            (seen["detail"], "3,910원", seen["order_total"], "7,820원"),
            f"장바구니 단가 {seen['cart_unit']} · 합계 {seen['cart_total']} / 상세 {seen['detail']} · 주문 {seen['order_total']}"
            " (규칙: 단가 3,910원 · 합계 7,820원)",
        )

    # 기능: 할인율 설정만 바꾸면 다섯 화면이 모두 따라간다 (G1)
    def test_g1_all_five_screens_follow_setting(self):
        with override_settings(MEMBER_DISCOUNT_RATES={"basic": 0, "gold": 15}):  # Given: 테스트 안에서만 15%로 덮어쓴다
            report = follow_report(screen_prices(self.client, WALNUT, quantity=2, tier="gold"))  # When
        following = sum(ok for ok, _ in report.values())
        self.assertEqual(following, len(report), describe_follow(report))  # Then: 5/5

    # 기능: 할인율은 설정 한 곳에서만 읽고, 화면 코드에 숫자를 적지 않는다 (G2)
    def test_g2_single_setting_read_and_no_hardcoded_rate(self):
        found = source_report()  # When: 앱 코드를 훑는다
        self.assertEqual(
            (len(found["setting_reads"]), len(found["literals"])),
            (1, 0),
            f"설정 참조 {len(found['setting_reads'])}곳 {found['setting_reads']} · "
            f"하드코딩 {len(found['literals'])}곳 {found['literals']} (규칙: 설정 참조 1곳 · 하드코딩 0곳)",
        )
