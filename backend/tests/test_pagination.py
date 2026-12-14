import unittest

from pydantic import BaseModel, ValidationError

from app.schemas.pagination import PaginatedResponse, PaginationParams
from app.utils.pagination import build_page, paginate_sequence


class Item(BaseModel):
    name: str


class PaginationTests(unittest.TestCase):
    def test_slice_and_navigation(self):
        source = list(range(25))
        page = paginate_sequence(source, PaginationParams(page=2))
        self.assertEqual(page.model_dump(), {
            "items": list(range(10, 20)), "total": 25, "page": 2,
            "items_per_page": 10, "total_pages": 3, "has_next": True,
            "has_previous": True,
        })
        self.assertEqual(source, list(range(25)))

    def test_empty_last_and_out_of_range_pages(self):
        for total, page, expected_items, pages, previous in (
            (0, 1, [], 0, False), (0, 3, [], 0, False),
            (11, 2, [10], 2, True), (10, 1, list(range(10)), 1, False),
            (11, 8, [], 2, True),
        ):
            with self.subTest(total=total, page=page):
                result = paginate_sequence(list(range(total)), PaginationParams(page=page))
                self.assertEqual(result.items, expected_items)
                self.assertEqual(result.total_pages, pages)
                self.assertFalse(result.has_next)
                self.assertEqual(result.has_previous, previous)

    def test_build_page_does_not_reslice_database_results(self):
        result = build_page([Item(name="item")], 21, PaginationParams(page=3))
        typed = PaginatedResponse[Item].model_validate(result.model_dump())
        self.assertEqual(typed.items[0].name, "item")
        self.assertEqual(typed.total, 21)

    def test_invalid_parameters(self):
        for kwargs in ({"page": 0}, {"page": -1}, {"items_per_page": 0}, {"items_per_page": 101}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValidationError):
                PaginationParams(**kwargs)
