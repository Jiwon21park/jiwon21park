# 문제 2 코드 리뷰 (review-diff)

기준: `baseline-2` 뒤 바뀐 줄(`git diff baseline-2`) · `git status` · `check.py 2` 출력.

## 필수 수정

없음

## 확인한 것

| 구분 | 결과 | 근거 |
|---|---|---|
| 범위 | 지켰다 | 바뀐 앱 파일은 `catalog/pricing.py`(새 파일) · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html` 다섯 개로 「수정 파일」과 같다. 테스트 · `harness/` · `docs/` · `bakery/settings.py`(할인율 값, 제약 3) · `templates/catalog/*.html`은 바뀌지 않았다 |
| 기능 | 그대로다 | `[영향 범위] 바꿀 코드 8곳 → 영향을 받는 기능 7개 · 그중 테스트가 없는 기능 0개` · `[회귀 테스트] 4개 중 4개 통과`(P1 · P2 · P3 · P4) |
| 요청 | 끝냈다 | `[재현 테스트] 3개 중 3개 통과`(C1 · G1 · G2). 장바구니 · 주문 · 목록 · 상세가 모두 `pricing.member_price`를 부르고, 설정 읽기는 `pricing.py`의 `discount_rate` 한 줄이며, 배너 문구 형식은 그대로다(제약 4) |

## 참고

| 위치 | 내용 | 조치 |
|---|---|---|
| `catalog/pricing.py` `discount_rate` | 설정에 없는 등급은 예전에는 `KeyError`였는데 지금은 할인 0으로 처리된다. 등급은 `basic` · `gold`뿐이라 지금은 영향이 없다 | 조치 불필요. 알아 두기만 한다 |
| `[범위]` 줄 | 리뷰어는 측정 기록을 다시 쓰지 않으려고 `--label after`를 돌리지 않고 `git diff baseline-2`로 직접 확인했다 | 부른 쪽이 `check.py 2 --label after`로 `[범위]`를 확인한다(5단계) |

## 사람이 판단할 것

- 장바구니 금액이 3,920원에서 3,910원으로 바뀌는 것이 규칙(P2, 10원 미만 버림)대로인지 확인한다.
