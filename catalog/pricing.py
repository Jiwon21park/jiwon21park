"""회원 등급별 가격 계산(한 곳).

목록 · 상세 · 장바구니 · 주문과 헤더 배너가 모두 이 파일의 함수를 쓴다. 할인율은 운영 설정에서만 읽는다(업무 규칙 docs/rules-2.md 제약 1 · 2).
"""

from django.conf import settings


def discount_rate(tier):
    """등급의 할인율(%). 운영 설정의 값이다. 설정에 없는 등급은 할인이 없다."""
    return settings.MEMBER_DISCOUNT_RATES.get(tier, 0)


def member_price(price, tier):
    """정가와 회원 등급으로 화면에 보일 단가(원)를 계산한다.

    할인이 없는 등급은 정가 그대로(P1). 할인이 있으면 정가 × (100 − 할인율) ÷ 100을 구한 뒤 10원 미만을 버린다(P2).
    """
    rate = discount_rate(tier)
    if not rate:
        return price
    discounted = price * (100 - rate) // 100
    return discounted - discounted % 10
