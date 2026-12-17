"""기능 ID · 테스트 ID 검사 — 상품 목록(CATALOG) · 회원가(PRICING) · 공통(COMMON) 영역(교정 2 · 3).

검사 로직은 catalog/tests/ids.py에 있다. 매핑(notes/FEATURE_MAP.md)과 테스트 주석이 어긋나면 어디가 어긋났는지 글로 보여 준다.
"""

from django.test import SimpleTestCase

from catalog.tests import ids

DOMAINS = ("CATALOG", "PRICING", "COMMON")


class FeatureIdTests(SimpleTestCase):
    def test_map_has_rows_for_these_domains(self):
        rows = [row for row in ids.read_map() if row["feature_id"].split("-")[1] in DOMAINS]
        self.assertGreater(len(rows), 0, "매핑에서 이 영역의 기능 행을 읽지 못했다")

    def test_ids_are_well_formed_unique_and_match_tests(self):
        self.assertEqual(ids.problems(DOMAINS), [])

    def test_checklist_ids_exist_in_map(self):
        self.assertEqual(ids.checklist_problems(DOMAINS), [])
