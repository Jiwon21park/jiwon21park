"""문제 3 회귀 테스트 — 픽업 예약의 지킬 기능 (고치기 전후 모두 통과해야 한다).

맞는 결과는 업무 규칙(docs/rules-3.md)으로 정한 결과다. 화면에 보이는 안내 문구와 저장된 수(예약 · 알림)로만 확인한다.
테스트 이름은 검증 기준(harness/CONTRACT-3.md)의 번호로 시작한다. 지금 틀린 휴무 요일 · 하루 합계는 재현 테스트(test_3_problem)가 맡는다.

공통 조건: 본점 08:00~20:00 월요일 휴무, 호두 깜빠뉴(본점 하루 한도 12개), 지금은 2026-12-01(화) 14:00(서울 시각).
픽업 날짜는 화~토로 잡는다 — 월요일 · 일요일은 이번에 고칠 휴무 요일 판단이 걸려 있다.
"""

from django.test import TestCase

from catalog.tests.factories import make_category, make_product
from reservations.models import DailyCapacity
from reservations.tests.flow import frozen_now, make_pickup_store, reserve, saved_counts

NOW = "2026-12-01 14:00"  # 화요일
WALNUT = "walnut-campagne"
DONE = "예약 완료"
MSG_HOURS = "픽업 시각은 08:00~19:30 사이여야 합니다."  # RP2
MSG_LEAD = "픽업은 지금부터 2시간 뒤부터 예약할 수 있습니다."  # RP3
MSG_DAYS = "픽업은 오늘부터 7일 이내로만 예약할 수 있습니다."  # RP4
MSG_QUANTITY = "한 번에 1~10개까지 예약할 수 있습니다."  # RP5
MSG_OVER_2 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 2개)."  # RP6
MSG_OVER_0 = "선택한 날의 예약 가능 수량을 넘었습니다(남은 수량 0개)."  # RP6


class PickupFeatureTests(TestCase):
    def setUp(self):
        self.store = make_pickup_store("본점", opens=8, closes=20, closed_weekday=0)  # 08:00~20:00, 월요일 휴무
        product = make_product("호두 깜빠뉴", make_category("식빵·하드빵", "bread", 1), price=4350, slug=WALNUT)
        DailyCapacity.objects.create(store=self.store, product=product, daily_limit=12)  # 본점 하루 한도 12개

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-001
    def test_ok_valid_reservation_saved_with_notification(self):
        with frozen_now(NOW):  # Given: 본점 · 호두 깜빠뉴, 지금 2026-12-01 14:00
            result = reserve(self.client, self.store, WALNUT, 2, "2026-12-02", "11:00")  # When: 수요일 11:00에 2개
        self.assertTrue(result["ok"], result["message"])  # Then: 「예약 완료」
        self.assertEqual(saved_counts(), {"reservations": 1, "notifications": 1})  # 예약 1건 · 알림 1건

    # 기능: 규칙을 모두 지킨 예약은 받고, 예약 1건과 매장 알림 1건을 저장한다 (OK) · F-PICKUP-001 · T-PICKUP-001-FUNC-002
    def test_ok_rejected_reservation_saves_nothing(self):
        with frozen_now(NOW):  # Given: 규칙을 어기는 예약(수량 11개)
            result = reserve(self.client, self.store, WALNUT, 11, "2026-12-02", "11:00")  # When
        self.assertEqual(result["message"], MSG_QUANTITY)  # Then: 안내로 거절한다
        self.assertEqual(saved_counts(), {"reservations": 0, "notifications": 0})  # 아무것도 저장하지 않는다

    # 기능: 픽업 시각은 영업시간 안, 마감 30분 전까지만 받는다 (RP2) · F-PICKUP-002 · T-PICKUP-002-FUNC-001
    def test_rp2_pickup_time_within_hours_until_30_minutes_before_close(self):
        for pickup_time, expected in [("19:30", DONE), ("19:31", MSG_HOURS), ("08:00", DONE), ("07:59", MSG_HOURS)]:  # Given: 경계의 양쪽
            with self.subTest(pickup_time=pickup_time):
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, WALNUT, 2, "2026-12-02", pickup_time)  # When: 수요일 그 시각에 2개
                self.assertEqual(DONE if result["ok"] else result["message"], expected)  # Then: 접수 또는 안내

    # 기능: 픽업은 지금부터 2시간 뒤부터 받는다 (RP3) · F-PICKUP-003 · T-PICKUP-003-FUNC-001
    def test_rp3_pickup_two_hours_from_now(self):
        for pickup_time, expected in [("16:00", DONE), ("15:59", MSG_LEAD)]:  # Given: 지금 14:00, 정확히 2시간 뒤와 1분 모자란 시각
            with self.subTest(pickup_time=pickup_time):
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, WALNUT, 2, "2026-12-01", pickup_time)  # When: 오늘 그 시각에 2개
                self.assertEqual(DONE if result["ok"] else result["message"], expected)  # Then

    # 기능: 픽업 날짜는 오늘부터 7일 이내만 받는다 (RP4) · F-PICKUP-004 · T-PICKUP-004-FUNC-001
    def test_rp4_pickup_within_seven_days(self):
        for pickup_date, expected in [("2026-12-08", DONE), ("2026-12-09", MSG_DAYS)]:  # Given: 7일째(화)와 8일째(수)
            with self.subTest(pickup_date=pickup_date):
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, WALNUT, 2, pickup_date, "11:00")  # When: 11:00에 2개
                self.assertEqual(DONE if result["ok"] else result["message"], expected)  # Then

    # 기능: 한 번에 1~10개만 받는다 (RP5) · F-PICKUP-005 · T-PICKUP-005-FUNC-001
    def test_rp5_quantity_one_to_ten(self):
        # Given: 경계의 양쪽(날짜를 달리해 서로의 하루 한도에 걸리지 않게 한다)
        for quantity, pickup_date, expected in [
            (1, "2026-12-02", DONE),
            (10, "2026-12-03", DONE),
            (0, "2026-12-04", MSG_QUANTITY),
            (11, "2026-12-05", MSG_QUANTITY),
        ]:
            with self.subTest(quantity=quantity):
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, WALNUT, quantity, pickup_date, "11:00")  # When
                self.assertEqual(DONE if result["ok"] else result["message"], expected)  # Then

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-001
    def test_rp6_same_time_over_limit(self):
        with frozen_now(NOW):
            reserve(self.client, self.store, WALNUT, 10, "2026-12-02", "11:00")  # Given: 11:00에 10개가 이미 있다(한도 12개)
            result = reserve(self.client, self.store, WALNUT, 3, "2026-12-02", "11:00")  # When: 같은 시각에 3개
        self.assertEqual(result["message"], MSG_OVER_2)  # Then: 10 + 3 > 12 → 남은 수량 2개 안내
        self.assertEqual(saved_counts()["reservations"], 1)  # 거절한 예약은 저장하지 않는다

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-002
    def test_rp6_same_time_exact_limit_accepted(self):
        with frozen_now(NOW):
            reserve(self.client, self.store, WALNUT, 10, "2026-12-02", "11:00")  # Given: 11:00에 10개가 이미 있다(한도 12개)
            result = reserve(self.client, self.store, WALNUT, 2, "2026-12-02", "11:00")  # When: 같은 시각에 2개
        self.assertTrue(result["ok"], result["message"])  # Then: 10 + 2 = 12 → 한도를 딱 채워 접수
        self.assertEqual(saved_counts()["reservations"], 2)

    # 기능: 같은 시각에 몰린 예약이 하루 한도를 넘으면 남은 수량을 안내하고 거절한다 (RP6) · F-PICKUP-006 · T-PICKUP-006-FUNC-003
    def test_rp6_full_day_says_zero_left(self):
        with frozen_now(NOW):
            reserve(self.client, self.store, WALNUT, 10, "2026-12-02", "11:00")  # Given: 11:00에 12개(한도)를 채운다
            reserve(self.client, self.store, WALNUT, 2, "2026-12-02", "11:00")
            result = reserve(self.client, self.store, WALNUT, 1, "2026-12-02", "11:00")  # When: 같은 시각에 1개 더
        self.assertEqual(result["message"], MSG_OVER_0)  # Then: 12 + 1 > 12 → 남은 수량 0개 안내

    # 기능: 여러 규칙을 함께 어기면 우선순위가 가장 높은 안내 하나만 보인다 (PRIO) · F-PICKUP-007 · T-PICKUP-007-FUNC-001
    def test_prio_only_highest_priority_message_shown(self):
        # Given: 여러 규칙을 함께 어기는 입력(수량 → 날짜 범위 → 영업시간 → 2시간 순서로 처음 걸린 안내)
        for quantity, pickup_date, pickup_time, expected in [
            (11, "2026-12-09", "07:59", MSG_QUANTITY),  # 수량 + 8일째 + 영업시간 전
            (2, "2026-12-09", "07:59", MSG_DAYS),  # 8일째 + 영업시간 전
            (2, "2026-12-01", "07:59", MSG_HOURS),  # 영업시간 전 + 2시간 전(오늘 아침)
        ]:
            with self.subTest(quantity=quantity, pickup_date=pickup_date):
                with frozen_now(NOW):
                    result = reserve(self.client, self.store, WALNUT, quantity, pickup_date, pickup_time)  # When
                self.assertEqual(result["message"], expected)  # Then: 안내 하나만 보인다
