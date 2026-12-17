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

---

## 두 번째 리뷰 — code-review (Standards · Spec 두 축, 범위 `baseline-3 ~ HEAD`)

문제 3 담당 서브에이전트가 읽기만 하고 돌려준 보고다. 범위는 교안의 `fixed-2 ~ 지금`이 아니라 `baseline-3 ~ HEAD`다. 이 저장소에서는 `baseline-3`이 `fixed-2` 뒤에 있어서, `fixed-2`부터 보면 테스트 · `CLAUDE.md` · 스킬까지 리뷰 대상에 섞인다. 지적은 가설이라 표의 「확인」 칸에 메인 대화가 코드에서 다시 본 결과를 적었다. 검사 명령은 돌리지 않았다(읽기 전용).

### 필수 수정

| 축 | 내용 |
|---|---|
| Standards | 없음 — 바뀐 앱 파일은 승인된 「수정 파일」 `reservations/views.py` 하나이고, 고치지 않는 폴더(`docs/` · `harness/*.py` · 테스트 · seed · `bakery/diagnostics.py`)는 diff에 없다. 안내 문구와 설정 숫자는 그대로(제약 3)이고 테스트 값에 맞춘 상수 · 분기도 없다 |
| Spec | 없음 — RP1(`views.py:51` `weekday()`와 `closed_weekday` 비교), RP6(서울 자정 이상 · 다음 자정 미만, 12개를 딱 채우면 접수, 다른 날은 세지 않음), 안내 우선순위(수량 → 날짜 → 휴무 → 영업시간 → 2시간 → 한도, 제약 1), 저장과 알림 1건씩(제약 2)이 모두 규칙과 같다 |

### 참고

| 축 | 내용 | 확인 |
|---|---|---|
| Standards | possible Duplicated Code: `timezone.make_aware(datetime.datetime.combine(...))`가 `pickup_at`(`views.py:42`)과 `day_start` · `day_end`(`views.py:66-67`) 세 곳에서 같은 모양으로 반복된다 | 사실. 하루 범위 두 줄이 이번 수정이 더한 것이다. 작은 도우미로 뽑을 수 있지만 판단 사항이고 수정 파일 안의 정리라, 지금은 하지 않는다 |
| Standards | possible Divergent Change: `reservation_new` 한 함수가 입력 해석 · 규칙 판단 · 저장을 모두 한다 | 이전부터 있던 구조다. 원인 분석에서 방법 B(`rules.py`로 분리)를 일부러 쓰지 않았다(`notes/analysis-3.md`) |
| Spec | (a) 빠진 것 · (b) 요청하지 않은 동작 · (c) 틀려 보이는 것 | 모두 없음 |
| Spec | 추측: RP4는 서울 시각의 `now.date()` 기준이다 | 이전부터 같은 판단이고 이번 범위 밖이다 |
| Spec | 추측: 본점 외 매장의 휴무 요일을 직접 확인하지 못했다 | `test_c1_other_store_follows_its_own_closed_weekday`가 지킨다 |
| 기록 | `notes/FEATURE_MAP.md`가 이 diff에 없고, 편집 도구만 썼는지는 git으로 알 수 없다 | 매핑은 3단계 커밋에서 이미 적었고 이번 수정은 파일 경로 · 기능이 바뀌지 않아 갱신할 것이 없다. 파일은 편집 도구로만 고쳤다 |

한 줄 요약: Standards 필수 0 · 참고 4(가장 큰 문제: 세 곳에서 반복되는 `make_aware(combine…)`), Spec 필수 0 · 참고 2(명세 어긋남은 찾지 못함).
