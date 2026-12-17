# 문제 2 원인 분석 — 골드 회원 금액이 화면마다 다르다

고치지 않고 코드를 읽어 정했다. 근거는 `docs/request-2.md` · `docs/rules-2.md` · `notes/problems.md` · `harness/CONTRACT-2.md` 「재현」 · 직접 연 코드다.

## 1. 왜 화면마다 다른가

요청을 따라간 길(뷰 `catalog.shop_views`): 목록 `catalog/views.py:product_list` → `templates/catalog/product_list.html:22` → 필터 `catalog/templatetags/member.py:member_price` / 상세·장바구니·주문 `catalog/shop_views.py` / 배너 `templates/partials/header_extra.html:11`(`base.html:57`이 모든 화면에 넣는다).

회원가 계산이 **화면마다 따로 있고**, 서로 다르게 쓰였다.

| 화면 | 코드 | 계산 | 호두 깜빠뉴(4,350원, 골드 10%) |
|---|---|---|---|
| 목록 | `templatetags/member.py:16-18` | 설정을 읽고 `정가 × (100 − 할인율) ÷ 100`, 10원 미만 버림 | 3,915 → **3,910원** (규칙과 같음) |
| 상세 | `shop_views.py:17-19` | 위와 같은 식을 한 번 더 적음 | **3,910원** (규칙과 같음) |
| 장바구니 | `shop_views.py:68-70` | 설정을 읽지 않고 `정가 × 0.9`를 **10원 단위 반올림**(`ROUND_HALF_UP`) | 3,915 → **3,920원**, 2개 7,840원 |
| 주문 | `shop_views.py:91-92` | 설정을 읽지 않고 `정가 × 0.9`를 **10원 미만 버림** | 3,915 → **3,910원**, 2개 7,820원 |
| 헤더 배너 | `header_extra.html:11` | 「골드 회원 10% 할인」 문구를 글자로 적음 | 「골드 회원 10% 할인」 |

### 맞춰 보기 — 읽은 대로 계산한 값 vs 잰 숫자

| 항목 | 읽은 대로 계산 | 잰 값 |
|---|---|---|
| 장바구니 단가 | 4,350 × 0.9 = 3,915 → 10원 단위 반올림(3,915는 5 이상이라 올림) = 3,920원 | 3,920원 |
| 장바구니 합계 | 3,920 × 2 | 7,840원 |
| 주문 금액 | 4,350 × 0.9 = 3,915 → 10원 미만 버림 = 3,910원, × 2 | 7,820원 |
| 상세 · 목록 | 4,350 × 90 ÷ 100 = 3,915 → 3,910원 | 3,910원 |
| 설정 15%로 덮어쓰기 | 목록 · 상세만 설정을 읽는다 → 2/5 | 설정 반영 화면 2/5 |
| 15%로 바꿀 곳 | 설정 1 + 장바구니(`:70`) · 주문(`:92`) · 배너(`:11`) = 4곳 | 4곳 |
| 하드코딩 | `shop_views.py:70` · `:92` · `header_extra.html:11` | 3곳 |
| 설정 참조 | `shop_views.py:17` · `member.py:16` | 2곳 |

모든 숫자가 코드에서 계산한 값과 같다. 원인: **회계 규칙(할인율 읽기 · 곱하기 · 10원 미만 버림)이 다섯 화면에 흩어져 복사되어 있고, 장바구니는 반올림, 주문은 버림으로 서로 다르며, 장바구니 · 주문 · 배너는 설정을 읽지 않고 0.9와 「10%」를 직접 적었다.** 증상 둘(금액 불일치, 15% 반영 실패)이 같은 뿌리다.

## 2. 어떻게 고치나 — 두 방법 비교

| | 방법 A (추천) | 방법 B |
|---|---|---|
| 내용 | 새 파일 `catalog/pricing.py`에 회원가 계산을 한 곳으로 모은다(할인율을 설정에서 읽는 곳도 이 파일 한 곳). 상세 · 장바구니 · 주문 · 목록 필터가 이 함수를 부르고, 배너는 컨텍스트로 받은 할인율을 쓴다 | 기존 `catalog/templatetags/member.py`의 `member_price`를 공용 함수로 삼아 뷰가 그것을 import한다 |
| 바꾸는 파일 | 5개: `catalog/pricing.py`(새 파일) · `catalog/shop_views.py` · `catalog/templatetags/member.py` · `catalog/context_processors.py` · `templates/partials/header_extra.html` | 4개: `member.py` · `shop_views.py` · `context_processors.py` · `header_extra.html` |
| 화면 값 | P1~P4와 표시 형식 그대로. 장바구니만 3,920 → 3,910원으로 규칙대로 바뀐다 | 같음 |
| 장단점 | 공용 계산이 템플릿 도우미 파일이 아닌 자기 파일에 있다. 뷰가 템플릿 태그 모듈에 기대지 않는다 | 파일이 1개 적지만, 뷰 · 컨텍스트 프로세서가 템플릿 태그 모듈을 import하는 구조가 된다 |
| 15%로 바꿀 곳 | 설정 1곳 | 설정 1곳 |

추천: **방법 A**. 요청이 「설정 한 줄」이므로 계산의 자리를 하나로 정리하는 편이 낫다(검증 도구도 `catalog/pricing.py`를 앱 코드 후보로 이미 알고 있다 — `harness/problems/p2_member_price.py` `APP_CODE`). 파일 수만 보면 B가 하나 적다.

고칠 때 지킬 점(수정 스킬용 메모):
- 설정 접근은 `pricing.py` **한 곳 한 줄**이어야 한다(G2: 설정 참조 1곳). 주석이 아닌 곳(독스트링 포함)에 `MEMBER_DISCOUNT_RATES`나 `0.9` · `10%`를 적지 않는다.
- 일반 등급(할인율 0)은 정가를 그대로 돌려준다(P1). 끝자리 버림을 정가에 적용하면 2,995원 같은 정가가 2,990원이 된다.
- 계산은 정수로 한다: `정가 × (100 − 할인율) ÷ 100`(버림 나눗셈) 뒤 일의 자리를 버린다(15%: 3,697 → 3,690).
- 배너 문구는 「골드 회원 {할인율}% 할인」 형식 그대로, 숫자만 컨텍스트에서 받는다. 설정값(`bakery/settings.py`)은 바꾸지 않는다(제약 3).

## 3. 영향 범위

| 바꿀 코드 | 이 코드를 쓰는 곳 | 영향을 받는 기능 |
|---|---|---|
| `shop_views.py:product_detail` (`:17-19`) | `catalog/urls.py:10` → `product_detail.html:9` | 상세의 골드 회원가 (P2) |
| `shop_views.py:cart_view` (`:68-73`) | `catalog/urls.py:12` → `cart.html:13-15,20` | 장바구니 단가 · 줄 금액 · 합계 (C1 · P3), 일반 등급의 정가 (P1) |
| `shop_views.py:order_create` (`:91-97`) | `catalog/urls.py:15-16` → `order_complete.html:12-19` | 주문 완료 단가 · 금액, 저장되는 주문 금액 (P3) |
| `templatetags/member.py:member_price` | `product_list.html:22`(`product_list`) | 목록의 회원가 칸 (P2) |
| `context_processors.py:member` + `header_extra.html:11` | `bakery/settings.py`의 컨텍스트 프로세서 → `base.html:57`(모든 화면) | 헤더 배너 할인율 (P4), 할인율 설정만 바꾸면 다섯 화면이 따라가는 기능 (G1 · G2) |

- 함께 영향받는 화면: **헤더 배너는 `base.html:57`이 모든 화면에 넣는다** — 예약 화면(`reservations/new.html` · `done.html`)과 홈 · 목록 · 상세 · 장바구니 · 주문 완료가 같은 코드를 실행한다. 주문 완료 화면은 저장된 주문 줄을 읽기만 하므로 표시 코드는 그대로다.
- 영향이 없는 것: 상품 목록의 재료 · 재고 · 별점 칸(문제 1), 픽업 예약 접수 규칙(문제 3), 설정값 자체(`bakery/settings.py`).
- **체크리스트(`notes/keep-2.md`)에 없는 기능**: 지금은 예시 한 줄(P1)뿐이다. 영향을 받는 기능 전부(P2 · P3 · P4와 예시 P1)를 ★로 옮겨 적고 정답 데이터셋을 붙여야 한다. 목록의 회원가 칸 · 주문 완료 금액도 P2 · P3 데이터셋에서 함께 확인한다.

## 4. 건드리지 않을 것

`bakery/settings.py`(설정값은 운영팀이 정한다, 제약 3) · `templates/catalog/*.html`(표시 형식 유지, 제약 4) · `catalog/models.py` · `catalog/views.py` · `reservations/` · seed · `bakery/diagnostics.py` · 테스트 · `harness/`의 `.py` · `docs/`.

## 5. 아직 확인하지 못한 것(추측)

- 배너 문구를 `{{ 할인율 }}%` 꼴로 쓰면 하드코딩 검사(`10%`)에는 걸리지 않지만, 숫자 자리의 모양(소수 할인율 등)은 설정에 정수만 있다고 가정했다.
- 수정 후 설정 참조 1곳 · 하드코딩 0곳은 코드로 센 값이다. 고친 뒤 `check.py 2 --label after`로 잰다.
