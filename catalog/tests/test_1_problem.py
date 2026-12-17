"""문제 1 재현 테스트 — 목록을 여는 쿼리 수가 상품 수와 무관해야 한다 (고치기 전에는 실패가 정상, 고친 뒤 통과).

통과 조건은 업무 요청(상품이 늘어도 목록 시간이 함께 늘지 않는다)에서 온 것이다: 상품 5개일 때와 25개일 때
`/products/`를 한 번 열 때의 쿼리 수가 같고(증가 0), 8개 이하여야 한다.
"""

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext

from catalog.tests.factories import make_category, make_products, make_store

MAX_QUERIES = 8


class ProductListQueryCountTest(TestCase):
    def count_queries(self):
        with CaptureQueriesContext(connection) as captured:
            response = self.client.get("/products/")
        self.assertEqual(response.status_code, 200)
        return len(captured.captured_queries)

    # 기능: 목록을 여는 쿼리 수가 상품 수와 무관하다
    def test_g1_query_count_independent_of_product_count(self):
        category = make_category("대량", "bulk", display_order=1)
        stores = [make_store(), make_store(), make_store(is_open=False)]
        make_products(5, category, stores)
        few = self.count_queries()
        make_products(20, category, stores)
        many = self.count_queries()
        self.assertEqual(
            many - few,
            0,
            f"상품 5개 → 쿼리 {few}개, 상품 25개 → 쿼리 {many}개({many - few}개 증가). 증가 0개여야 한다",
        )
        self.assertLessEqual(many, MAX_QUERIES, f"상품 25개 → 쿼리 {many}개(최대 {MAX_QUERIES}개)")
