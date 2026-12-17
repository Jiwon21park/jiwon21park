"""문제 1 회귀 테스트 — 상품 목록의 지킬 기능 (고치기 전후 모두 통과해야 한다).

맞는 값은 업무 규칙(docs/rules-1.md)으로 계산한 값이다. 화면에 보이는 글자(표의 칸 · 링크)로만 확인하고,
쿼리 모양 · 함수 이름은 확인하지 않는다. 테스트 이름은 검증 기준(harness/CONTRACT-1.md)의 번호로 시작한다.
"""

import re

from django.test import TestCase

from catalog.models import Review, Stock
from catalog.tests.factories import make_category, make_product, make_store
from catalog.tests.pages import by_name, names, read_rows

RATING_HEAD = re.compile(r"<h2>리뷰\s*<span[^>]*>(.*?)</span>", re.S)
ROW_COUNT = re.compile(r'id="row-count">\s*(.*?)\s*</span>', re.S)


class ProductListFeatureTests(TestCase):
    def rows(self, url="/products/"):
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, f"{url} 응답 {response.status_code}")
        return read_rows(response.content)

    def one_row(self, product):
        """상품 하나가 있는 목록에서 그 상품의 행."""
        rows = [row for row in self.rows() if row["slug"] == product.slug]
        self.assertEqual(len(rows), 1, f"{product.name} 행 {len(rows)}줄(1줄이어야 한다)")
        return rows[0]

    def detail_rating(self, product):
        html = self.client.get(f"/products/{product.slug}/").content.decode("utf-8")
        found = RATING_HEAD.search(html)
        self.assertIsNotNone(found, f"{product.name} 상세에서 리뷰 머리를 찾지 못했다")
        return " ".join(found.group(1).split())

    # 기능: 판매 중인 상품만 목록에 보인다
    def test_r1_only_active_products_listed(self):
        cake = make_category("케이크", "cake", 1)
        active = [make_product(f"판매 {i}", cake) for i in range(5)]
        make_product("판매 중지 상품", cake, is_active=False)
        shown = names(self.rows())
        self.assertEqual(len(shown), 5, f"판매 중 5개 + 판매 중지 1개 → {len(shown)}줄(5줄이어야 한다)")
        self.assertNotIn("판매 중지 상품", shown)
        self.assertEqual(sorted(shown), sorted(p.name for p in active))

    # 기능: 종류 순서대로, 같은 종류 안에서는 상품명 가나다순으로 나열한다
    def test_r2_order_by_category_then_name(self):
        bread = make_category("식빵", "bread", 2)
        cake = make_category("케이크", "cake", 1)
        make_product("우유 식빵", bread)
        make_product("호두 롤", cake)
        make_product("녹차 롤", cake)
        self.assertEqual(names(self.rows()), ["녹차 롤", "호두 롤", "우유 식빵"])

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_three_shown_without_more(self):
        product = make_product("재료 셋", make_category("케이크", "cake", 1), ingredients=["호두", "버터", "밀가루"])
        self.assertEqual(self.one_row(product)["ingredients"], "밀가루, 버터, 호두")

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_four_shows_three_and_one_more(self):
        product = make_product("재료 넷", make_category("케이크", "cake", 1), ingredients=["호두", "버터", "밀가루", "설탕"])
        self.assertEqual(self.one_row(product)["ingredients"], "밀가루, 버터, 설탕 외 1개")

    # 기능: 주요 재료는 가나다순 3개까지 보이고, 더 있으면 「외 N개」로 줄인다
    def test_r3_ingredients_sorted_by_name_not_insertion(self):
        product = make_product(
            "재료 다섯", make_category("케이크", "cake", 1), ingredients=["호두", "버터", "밀가루", "설탕", "달걀"]
        )
        self.assertEqual(self.one_row(product)["ingredients"], "달걀, 밀가루, 버터 외 2개")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock_sums_open_stores_only(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam, suwon = make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)
        product = make_product("재고 합", cake, stocks=[(main, 3), (gangnam, 4), (suwon, 10)])
        self.assertEqual(self.one_row(product)["stock"], "7개")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock_not_inflated_by_reviews(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam, suwon = make_store("본점"), make_store("강남점"), make_store("수원점", is_open=False)
        product = make_product(
            "재고 합 리뷰", cake, stocks=[(main, 3), (gangnam, 4), (suwon, 10)], reviews=[4, 5, (1, True)]
        )
        self.assertEqual(self.one_row(product)["stock"], "7개")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_closed_store_only_is_soldout(self):
        cake = make_category("케이크", "cake", 1)
        product = make_product("휴업만", cake, stocks=[(make_store("수원점", is_open=False), 5)])
        self.assertEqual(self.one_row(product)["stock"], "품절")

    # 기능: 재고는 영업 중인 매장만 더하고, 0이면 「품절」로 보인다
    def test_r4_stock_zero_soldout_and_one_boundary(self):
        cake = make_category("케이크", "cake", 1)
        main = make_store("본점")
        zero = make_product("재고 영", cake, stocks=[(main, 0)])
        one = make_product("재고 일", cake, stocks=[(main, 1)])
        no_row = make_product("재고 행 없음", cake)
        rows = by_name(self.rows())
        self.assertEqual(rows[zero.name]["stock"], "품절", "영업 매장 재고 0개")
        self.assertEqual(rows[one.name]["stock"], "1개", "영업 매장 재고 1개")
        self.assertEqual(rows[no_row.name]["stock"], "품절", "재고 행이 없는 상품")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_excludes_hidden_and_rounds_half_up(self):
        product = make_product(
            "별점 넷", make_category("케이크", "cake", 1), reviews=[4, 4, 5, 4, (1, True)]
        )
        self.assertEqual(self.one_row(product)["rating"], "4.3 (4)")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_none_when_no_visible_review(self):
        cake = make_category("케이크", "cake", 1)
        none = make_product("리뷰 없음", cake)
        hidden_only = make_product("숨김만", cake, reviews=[(1, True)])
        rows = by_name(self.rows())
        self.assertEqual(rows[none.name]["rating"], "리뷰 없음", "리뷰 0개")
        self.assertEqual(rows[hidden_only.name]["rating"], "리뷰 없음", "숨김 리뷰만 1개")

    # 기능: 별점은 숨김 리뷰를 뺀 평균과 리뷰 수로 보이고, 없으면 「리뷰 없음」이다
    def test_r5_rating_single_review(self):
        product = make_product("별점 하나", make_category("케이크", "cake", 1), reviews=[5])
        self.assertEqual(self.one_row(product)["rating"], "5.0 (1)")

    # 기능: 상품명을 누르면 그 상품의 상세 화면으로 간다
    def test_r6_name_links_to_detail(self):
        product = make_product("링크 상품", make_category("케이크", "cake", 1), slug="cake-001")
        row = self.one_row(product)
        self.assertEqual(row["href"], "/products/cake-001/")
        self.assertEqual(self.client.get(row["href"]).status_code, 200)

    # 기능: 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_stock_change_visible_on_next_request(self):
        cake = make_category("케이크", "cake", 1)
        main, gangnam = make_store("본점"), make_store("강남점")
        product = make_product("재고 변경", cake, stocks=[(main, 3), (gangnam, 4)])
        self.assertEqual(self.one_row(product)["stock"], "7개", "변경 전")
        Stock.objects.filter(product=product, store=main).update(quantity=8)
        self.assertEqual(self.one_row(product)["stock"], "12개", "본점 3 → 8로 바꾼 뒤(8 + 4)")

    # 기능: 재고 · 리뷰를 바꾸면 다음 요청에 바로 보인다
    def test_r7_review_change_visible_on_next_request(self):
        product = make_product("리뷰 변경", make_category("케이크", "cake", 1), reviews=[4])
        self.assertEqual(self.one_row(product)["rating"], "4.0 (1)", "변경 전")
        Review.objects.create(product=product, rating=5)
        self.assertEqual(self.one_row(product)["rating"], "4.5 (2)", "5점 리뷰를 더한 뒤")

    # 기능: 상품 상세의 별점도 목록과 같게 보인다
    def test_r8_detail_rating_matches_rule(self):
        cake = make_category("케이크", "cake", 1)
        four = make_product("상세 별점", cake, reviews=[4, 4, 5, 4, (1, True)])
        none = make_product("상세 리뷰 없음", cake)
        self.assertEqual(self.detail_rating(four), "4.3 (4)")
        self.assertEqual(self.detail_rating(none), "리뷰 없음")
        rows = by_name(self.rows())
        self.assertEqual(rows[four.name]["rating"], self.detail_rating(four), "목록과 상세의 별점")

    # 기능: 목록의 종류 칸에 그 상품의 종류 이름이 보인다
    def test_r9_category_column_shows_name(self):
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        a = make_product("종류 케이크", cake)
        b = make_product("종류 식빵", bread)
        rows = by_name(self.rows())
        self.assertEqual(rows[a.name]["category"], "케이크")
        self.assertEqual(rows[b.name]["category"], "식빵")

    # 기능: 종류를 고르면 그 종류의 판매 중 상품만 보이고 위쪽 개수도 그렇다
    def test_r10_category_filter_and_count(self):
        cake = make_category("케이크", "cake", 1)
        bread = make_category("식빵", "bread", 2)
        make_product("케이크 가", cake)
        make_product("케이크 나", cake)
        make_product("케이크 중지", cake, is_active=False)
        make_product("식빵 하나", bread)
        response = self.client.get("/products/?category=cake")
        self.assertEqual(names(read_rows(response.content)), ["케이크 가", "케이크 나"])
        found = ROW_COUNT.search(response.content.decode("utf-8"))
        self.assertIsNotNone(found, "위쪽 개수를 찾지 못했다")
        self.assertEqual(found.group(1), "2개")
