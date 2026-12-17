"""문제 3 재현 테스트 — 받으면 안 되는 픽업 예약이 들어온다 (고치기 전에는 실패가 정상, 고친 뒤 통과).

C1: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다. C2: 하루 한도는 시각이 달라도 그날 합계로 센다.
맞는 결과는 업무 규칙(docs/rules-3.md)으로 정한 결과다 — 지금 화면의 결과(월요일 접수 · 한도를 넘긴 접수)를 정답으로 옮겨 적지 않는다.

공통 조건: 본점 08:00~20:00 월요일 휴무, 호두 깜빠뉴(본점 하루 한도 12개), 지금은 2026-12-01(화) 14:00(서울 시각).
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
WALNUT = "walnut-campagne"
DONE = "예약 완료"
MSG_CLOSED = "선택한 날(월요일)은 본점 휴무일입니다."  # RP1
MSG_OVER_2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."  # RP6


class PickupProblemTests(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)  # 08:00~20:00, 월요일 휴무
        self.product = make_product("호두 깜빠뉴", make_category("식빵·하드빵", "bread", 1), price=4350, slug=WALNUT)
        DailyCapacity.objects.create(store=self.store, product=self.product, daily_limit=12)  # 본점 하루 한도 12개

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-001
    def test_c1_closed_monday_rejected(self):
        with frozen_now(NOW):  # Given: 본점은 월요일 휴무
            result = reserve(self.client, self.store, WALNUT, 2, "2026-12-07", "11:00")  # When: 가장 가까운 월요일 11:00에 2개
        self.assertEqual(result["message"], MSG_CLOSED)  # Then: 휴무 안내로 거절한다
        self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0})  # 거절하면 아무것도 저장하지 않는다

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-002
    def test_c1_non_closed_sunday_accepted(self):
        with frozen_now(NOW):  # Given: 일요일은 본점 휴무가 아니다
            result = reserve(self.client, self.store, WALNUT, 2, "2026-12-06", "11:00")  # When: 가장 가까운 일요일 11:00에 2개
        self.assertTrue(result["ok"], result["message"])  # Then: 「예약 완료」
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-003
    def test_c1_closed_day_message_comes_before_opening_hours(self):
        with frozen_now(NOW):  # Given: 휴무 요일(월요일)이면서 영업시간 밖(07:59)인 입력
            result = reserve(self.client, self.store, WALNUT, 2, "2026-12-07", "07:59")  # When
        self.assertEqual(result["message"], MSG_CLOSED)  # Then: 휴무(RP1)가 영업시간(RP2)보다 먼저 걸린다(제약 1)

    # 기능: 휴무 요일에는 거절하고, 휴무가 아닌 요일에는 받는다 (C1) · F-PICKUP-008 · T-PICKUP-008-REG-004
    def test_c1_other_store_follows_its_own_closed_weekday(self):
        gangnam = make_pickup_store("강남점", opens=9, closes=21, closed_weekday=6)  # Given: 강남점은 일요일 휴무
        for pickup_date, expected in [("2026-12-06", "선택한 날(일요일)은 강남점 휴무일입니다."), ("2026-12-05", DONE)]:  # 일요일 · 토요일
            with self.subTest(pickup_date=pickup_date):
                with frozen_now(NOW):
                    result = reserve(self.client, gangnam, WALNUT, 2, pickup_date, "11:00")  # When: 11:00에 2개
                self.assertEqual(DONE if result["ok"] else result["message"], expected)  # Then: 그 매장의 휴무 요일을 따른다

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-001
    def test_c2_limit_counts_whole_day(self):
        with frozen_now(NOW):
            reserve(self.client, self.store, WALNUT, 10, "2026-12-02", "11:00")  # Given: 11:00에 10개가 이미 있다(한도 12개)
            for quantity, expected in [(3, MSG_OVER_2), (2, DONE)]:  # 한도를 넘는 수량 · 딱 채우는 수량
                with self.subTest(quantity=quantity):
                    result = reserve(self.client, self.store, WALNUT, quantity, "2026-12-02", "12:00")  # When: 12:00에 예약
                    self.assertEqual(DONE if result["ok"] else result["message"], expected)  # Then: 10 + 3 > 12 거절 · 10 + 2 = 12 접수

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-002
    def test_c2_other_day_reservations_not_counted(self):
        with frozen_now(NOW):
            reserve(self.client, self.store, WALNUT, 10, "2026-12-03", "11:00")  # Given: 12-03 11:00에 10개가 있다
            result = reserve(self.client, self.store, WALNUT, 10, "2026-12-02", "12:00")  # When: 12-02 12:00에 10개
        self.assertTrue(result["ok"], result["message"])  # Then: 다른 날의 예약은 세지 않으므로 접수한다

    # 기능: 하루 한도는 시각이 달라도 그날 합계로 센다 (C2) · F-PICKUP-009 · T-PICKUP-009-REG-003
    def test_c2_limit_day_follows_seoul_date(self):
        # Given: 먼저 있는 예약 · 이번 예약 — 서울 08:00은 UTC로는 전날이라, 날짜를 UTC로 세면 어긋난다
        for prior_date, new_date, new_quantity, expected in [
            ("2026-12-02", "2026-12-02", 3, MSG_OVER_2),  # 같은 서울 날짜(UTC로는 12-01과 12-02) → 합친다: 10 + 3 > 12
            ("2026-12-04", "2026-12-03", 10, DONE),  # 다른 서울 날짜(UTC로는 같은 12-03) → 세지 않는다: 0 + 10 ≤ 12
        ]:
            with self.subTest(prior_date=prior_date, new_date=new_date):
                with frozen_now(NOW):
                    reserve(self.client, self.store, WALNUT, 10, prior_date, "08:00")  # 먼저 있는 08:00 예약 10개
                    result = reserve(self.client, self.store, WALNUT, new_quantity, new_date, "19:30")  # When: 19:30에 예약
                self.assertEqual(DONE if result["ok"] else result["message"], expected)  # Then: 서울 시각의 날짜로 센다
