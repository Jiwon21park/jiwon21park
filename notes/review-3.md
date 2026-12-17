# 문제 3 코드 리뷰 (review-diff)

기준: `baseline-3` 뒤 바뀐 줄(`git diff baseline-3`) · `git status` · `check.py 3` 출력. `fixed-2`는 `baseline-3`보다 앞 커밋이라 기준이 아니다.

## 필수 수정

없음

## 확인한 것

| 구분 | 결과 | 근거 |
|---|---|---|
| 범위 | 지켰다 | 바뀐 앱 파일은 `reservations/views.py` 하나(7줄 추가 · 2줄 삭제)로 「수정 파일」과 같다. 테스트 · `harness/*.py` · `docs/` · `status.py` · `models.py` · `bakery/settings.py`는 바뀌지 않았다 |
| 기능 | 그대로다 | `[영향 범위] … 그중 테스트가 없는 기능 0개` · `[회귀 테스트] 7개 중 7개 통과`(OK · RP2 · RP3 · RP4 · RP5 · RP6 · PRIO) · `test_3_ids.py` 3개 중 3개 통과 |
| 요청 | 끝냈다 | `[재현 테스트] 2개 중 2개 통과`(C1 4개 · C2 3개). 요청의 세 경우(월요일 거절 · 일요일 접수 · 한도 초과 거절)가 규칙 E2 · E3 · E8 · E9와 같고 문구 · 설정 숫자는 그대로다 |
| 휴무 판단 | 맞다 | `views.py:51`의 `pickup_date.weekday()`는 월 = 0 … 일 = 6으로 `closed_weekday`(`models.py`)와 `WEEKDAYS`와 같은 번호 체계다. 요일이나 날짜를 상수로 박은 곳이 없다 |
| 하루 합계 | 맞다 | `views.py:65-67`이 서울 자정(`make_aware`, `TIME_ZONE = "Asia/Seoul"` · `USE_TZ = True`)부터 다음 자정 전까지(`gte` · `lt`)로 거른다. 「예약 현황」 표의 날짜 기준(`status.py:25`)과 같다 |
| 우선순위 | 그대로다 | `if / elif` 순서(수량 → 날짜 → 휴무 → 영업시간 → 2시간 → 한도)가 그대로이고 바뀐 것은 휴무 줄의 조건식과 한도 줄의 쿼리뿐이다 |

## 참고

| 위치 | 내용 | 조치 |
|---|---|---|
| `reservations/views.py:51` | `elif` 줄이 주석 때문에 길어졌다 | 스타일이라 조치 불필요 |
| 줄바꿈 | git이 LF → CRLF 경고를 낸다. `--ignore-cr-at-eol`로 봐도 diff는 같다 | 조치 불필요 |
| 본점 외 매장 | 휴무 요일이 다른 매장을 화면에서 직접 확인하지는 않았다 | `test_c1_other_store_follows_its_own_closed_weekday`가 지킨다 |
