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

---

## 두 번째 리뷰 — code-review (Standards · Spec 두 축, 범위 `baseline-2 ~ fixed-2`)

문제 2 담당 서브에이전트가 읽기만 하고 돌려준 보고다. 지적은 가설이라, 표의 「확인」 칸에 메인 대화가 코드에서 다시 본 결과를 적었다. 검사 명령은 돌리지 않았다(읽기 전용).

### 필수 수정

| 축 | 내용 |
|---|---|
| Standards | 없음 — `CLAUDE.md`의 「공통 규칙」 · 「이름 규칙」 · 「폴더」를 어긴 곳이 없다. 앱 코드 5개 파일이 모두 승인된 「수정 파일」 안에 있고 테스트 · `harness/` · `docs/` · seed · `bakery/settings.py`는 바뀌지 않았다 |
| Spec | 없음 — 완료 조건 두 개와 P1~P4 · 제약 1~3이 코드에서 충족된다(설정 읽기 `catalog/pricing.py:11` 한 곳, `0.9` · 「10%」 글자 없음, 설정값 그대로) |

### 참고

| 축 | 내용 | 확인 |
|---|---|---|
| Standards | possible Middle Man: `catalog/templatetags/member.py:member_price`는 `pricing.member_price`를 넘기기만 한다 | 사실. 템플릿 필터 진입점이라 없앨 수 없다. 조치 없음 |
| Standards | possible Duplicated Code: `"show_member_price": tier != "basic"`가 두 곳에 있다 | 사실(`catalog/shop_views.py:18` · `catalog/context_processors.py:14`). 이전부터 있던 구조이고 이번 변경이 만든 것이 아니다. 이번에 합치지 않았다 |
| Standards | possible Primitive Obsession: 등급이 `"basic"` · `"gold"` 문자열로 흩어져 있다 | 이전부터 있던 구조. 조치 없음 |
| Spec | (b) 범위 넓히기, 경미: 설정에 없는 등급이 `KeyError` 대신 할인 0으로 처리된다(`pricing.py:11`의 `.get(tier, 0)`) | 사실. 첫 리뷰의 참고와 같다. 등급이 `basic` · `gold`뿐이라 지금은 영향이 없다 |
| Spec | (c) 미확인: 배너 문구가 「골드 회원 10% 할인」으로 나오는지 | 서브에이전트는 코드 읽기로만 추론했다. `test_p4_banner_shows_applied_rate`가 같은 문구를 확인하고 `[회귀 테스트] 4개 중 4개 통과`다 |
| 기록 | `notes/FEATURE_MAP.md`가 이 diff에 없다 | 이 범위의 앱 커밋에는 없는 것이 맞다. 매핑은 교정 3(별도 커밋)에서 문제 2 행까지 적었다 |

한 줄 요약: Standards 필수 0 · 참고 3(가장 큰 문제 없음), Spec 필수 0 · 참고 3(가장 큰 쟁점: 알 수 없는 등급을 조용히 할인 0으로 처리).
