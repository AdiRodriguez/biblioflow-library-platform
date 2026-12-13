"""Automated API tests for BiblioFlow."""

from datetime import date, timedelta
import unittest

from app import create_app


class LibraryAPITestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        })
        self.client = self.app.test_client()

    def test_book_crud_and_validation(self):
        # Create book
        res = self.client.post("/api/books", json={
            "title": "Clean Architecture",
            "author": "Robert C. Martin",
            "year_published": 2017,
            "category": "Software",
            "loan_type": 2,
        })
        self.assertEqual(res.status_code, 201)
        book = res.get_json()
        self.assertEqual(book["max_loan_days"], 5)
        self.assertTrue(book["is_available"])

        # Update book
        upd = self.client.put(f"/api/books/{book['id']}", json={"loan_type": 3})
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.get_json()["max_loan_days"], 2)

        # Invalid loan_type rejected
        bad = self.client.post("/api/books", json={
            "title": "Bad", "author": "Test", "year_published": 2020, "loan_type": 9
        })
        self.assertEqual(bad.status_code, 400)

        # Delete book
        delete_res = self.client.delete(f"/api/books/{book['id']}")
        self.assertEqual(delete_res.status_code, 200)

    def test_loan_lifecycle_conflict_and_overdue(self):
        book = self.client.post("/api/books", json={
            "title": "Flask Web Development",
            "author": "Miguel Grinberg",
            "year_published": 2018,
            "loan_type": 3,  # 2 days max
        }).get_json()

        customer = self.client.post("/api/customers", json={
            "name": "Dana Cohen",
            "city": "Tel Aviv",
            "age": 26,
        }).get_json()

        # Issue overdue loan (5 days ago, 2-day limit -> overdue)
        past_date = (date.today() - timedelta(days=5)).isoformat()
        loan_res = self.client.post("/api/loans", json={
            "book_id": book["id"],
            "customer_id": customer["id"],
            "loan_date": past_date,
        })
        self.assertEqual(loan_res.status_code, 201)
        loan = loan_res.get_json()
        self.assertEqual(loan["status"], "overdue")
        self.assertTrue(loan["is_overdue"])

        # Double-loan should return 409 Conflict
        dup = self.client.post("/api/loans", json={
            "book_id": book["id"],
            "customer_id": customer["id"],
        })
        self.assertEqual(dup.status_code, 409)

        # Deleting a loaned book or customer with active loan should fail (409)
        self.assertEqual(self.client.delete(f"/api/books/{book['id']}").status_code, 409)
        self.assertEqual(self.client.delete(f"/api/customers/{customer['id']}").status_code, 409)

        # Stats should reflect 1 overdue loan and 0 available books
        stats = self.client.get("/api/stats").get_json()
        self.assertEqual(stats["available_books"], 0)
        self.assertEqual(stats["overdue_loans"], 1)

        # Mark returned
        ret = self.client.put(f"/api/loans/{loan['id']}/return")
        self.assertEqual(ret.status_code, 200)
        self.assertEqual(ret.get_json()["status"], "returned")

        # Book is available again
        updated_book = self.client.get(f"/api/books/{book['id']}").get_json()
        self.assertTrue(updated_book["is_available"])


if __name__ == "__main__":
    unittest.main()
