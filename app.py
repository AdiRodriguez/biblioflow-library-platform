"""BiblioFlow — Library Inventory & Lending Management Platform.

A lightweight full-stack Flask + SQLAlchemy application for managing a book
catalog, library members, lending workflows, and overdue tracking.
"""

from datetime import date, timedelta
from typing import Optional
from flask import Flask, jsonify, render_template, request
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

LOAN_DURATION_DAYS = {
    1: 10,  # Standard loan: up to 10 days
    2: 5,   # Short loan: up to 5 days
    3: 2,   # Express loan: up to 2 days
}


class Book(db.Model):
    __tablename__ = "books"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    author = db.Column(db.String(120), nullable=False)
    year_published = db.Column(db.Integer, nullable=False)
    category = db.Column(db.String(80), nullable=False, default="General")
    loan_type = db.Column(db.Integer, nullable=False, default=1)

    loans = db.relationship("Loan", back_populates="book", cascade="all, delete-orphan")

    @property
    def is_available(self) -> bool:
        return not any(loan.return_date is None for loan in self.loans)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "author": self.author,
            "year_published": self.year_published,
            "category": self.category,
            "loan_type": self.loan_type,
            "max_loan_days": LOAN_DURATION_DAYS.get(self.loan_type, 10),
            "is_available": self.is_available,
        }


class Customer(db.Model):
    __tablename__ = "customers"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    city = db.Column(db.String(80), nullable=False)
    age = db.Column(db.Integer, nullable=False)
    email = db.Column(db.String(120), nullable=True)

    loans = db.relationship("Loan", back_populates="customer", cascade="all, delete-orphan")

    @property
    def active_loans_count(self) -> int:
        return sum(1 for loan in self.loans if loan.return_date is None)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "city": self.city,
            "age": self.age,
            "email": self.email or "",
            "active_loans_count": self.active_loans_count,
        }


class Loan(db.Model):
    __tablename__ = "loans"

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey("books.id"), nullable=False)
    loan_date = db.Column(db.Date, nullable=False, default=date.today)
    due_date = db.Column(db.Date, nullable=False)
    return_date = db.Column(db.Date, nullable=True)

    customer = db.relationship("Customer", back_populates="loans")
    book = db.relationship("Book", back_populates="loans")

    @property
    def is_overdue(self) -> bool:
        return self.return_date is None and date.today() > self.due_date

    @property
    def status(self) -> str:
        if self.return_date is not None:
            return "returned"
        if self.is_overdue:
            return "overdue"
        return "active"

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "customer_id": self.customer_id,
            "customer_name": self.customer.name if self.customer else "Unknown",
            "book_id": self.book_id,
            "book_title": self.book.title if self.book else "Unknown",
            "loan_date": self.loan_date.isoformat(),
            "due_date": self.due_date.isoformat(),
            "return_date": self.return_date.isoformat() if self.return_date else None,
            "status": self.status,
            "is_overdue": self.is_overdue,
        }


def seed_sample_data() -> None:
    """Populate realistic sample records if the database is empty."""
    if Book.query.first() or Customer.query.first():
        return

    books = [
        Book(title="Clean Code", author="Robert C. Martin", year_published=2008, category="Software Engineering", loan_type=1),
        Book(title="Designing Data-Intensive Applications", author="Martin Kleppmann", year_published=2017, category="Data Systems", loan_type=2),
        Book(title="Fluent Python", author="Luciano Ramalho", year_published=2022, category="Programming", loan_type=1),
        Book(title="The Pragmatic Programmer", author="Andrew Hunt & David Thomas", year_published=2019, category="Software Engineering", loan_type=1),
        Book(title="Atomic Habits", author="James Clear", year_published=2018, category="Productivity", loan_type=2),
        Book(title="Dune", author="Frank Herbert", year_published=1965, category="Science Fiction", loan_type=1),
        Book(title="Introduction to Algorithms", author="Thomas H. Cormen", year_published=2022, category="Computer Science", loan_type=3),
        Book(title="Sapiens", author="Yuval Noah Harari", year_published=2011, category="History", loan_type=1),
    ]
    customers = [
        Customer(name="Maya Cohen", city="Tel Aviv", age=27, email="maya.cohen@example.com"),
        Customer(name="Daniel Levi", city="Haifa", age=31, email="daniel.levi@example.com"),
        Customer(name="Noa Mizrahi", city="Jerusalem", age=24, email="noa.m@example.com"),
        Customer(name="Omer Shapiro", city="Herzliya", age=29, email="omer.s@example.com"),
        Customer(name="Yael Katz", city="Tel Aviv", age=35, email="yael.katz@example.com"),
    ]
    db.session.add_all(books + customers)
    db.session.flush()

    today = date.today()
    loans = [
        # Active loan
        Loan(
            customer_id=customers[0].id,
            book_id=books[0].id,
            loan_date=today - timedelta(days=2),
            due_date=today + timedelta(days=8),
        ),
        # Overdue loan (great for demonstrating overdue tracking)
        Loan(
            customer_id=customers[1].id,
            book_id=books[1].id,
            loan_date=today - timedelta(days=9),
            due_date=today - timedelta(days=4),
        ),
        # Returned loan
        Loan(
            customer_id=customers[2].id,
            book_id=books[5].id,
            loan_date=today - timedelta(days=14),
            due_date=today - timedelta(days=4),
            return_date=today - timedelta(days=6),
        ),
    ]
    db.session.add_all(loans)
    db.session.commit()


def create_app(test_config: Optional[dict] = None) -> Flask:
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///library.db"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    if test_config:
        app.config.update(test_config)

    CORS(app)
    db.init_app(app)

    # ---------- FRONTEND ----------
    @app.route("/")
    def index():
        return render_template("index.html")

    # ---------- ANALYTICS / STATS ----------
    @app.route("/api/stats", methods=["GET"])
    def get_stats():
        books = Book.query.all()
        customers = Customer.query.all()
        loans = Loan.query.all()

        available_books = sum(1 for b in books if b.is_available)
        active_loans = sum(1 for l in loans if l.status == "active")
        overdue_loans = sum(1 for l in loans if l.status == "overdue")
        returned_loans = sum(1 for l in loans if l.status == "returned")

        return jsonify({
            "total_books": len(books),
            "available_books": available_books,
            "checked_out_books": len(books) - available_books,
            "total_customers": len(customers),
            "active_loans": active_loans + overdue_loans,
            "overdue_loans": overdue_loans,
            "returned_loans": returned_loans,
        })

    # ---------- BOOKS API ----------
    @app.route("/api/books", methods=["GET"])
    def list_books():
        query_text = request.args.get("q", "").strip().lower()
        available_filter = request.args.get("available")

        books = Book.query.order_by(Book.id.desc()).all()
        if query_text:
            books = [
                b for b in books
                if query_text in b.title.lower()
                or query_text in b.author.lower()
                or query_text in b.category.lower()
            ]
        if available_filter in ("true", "false"):
            want_available = available_filter == "true"
            books = [b for b in books if b.is_available is want_available]

        return jsonify([b.to_dict() for b in books])

    @app.route("/api/books/<int:book_id>", methods=["GET"])
    def get_book(book_id: int):
        book = db.session.get(Book, book_id)
        if not book:
            return jsonify({"error": "Book not found"}), 404
        return jsonify(book.to_dict())

    @app.route("/api/books", methods=["POST"])
    def create_book():
        data = request.get_json(silent=True) or {}
        title = (data.get("title") or data.get("name") or "").strip()
        author = (data.get("author") or "").strip()
        category = (data.get("category") or "General").strip() or "General"

        if not title or not author:
            return jsonify({"error": "Both 'title' and 'author' are required."}), 400

        try:
            year_published = int(data.get("year_published"))
            loan_type = int(data.get("loan_type", 1))
        except (TypeError, ValueError):
            return jsonify({"error": "'year_published' and 'loan_type' must be integers."}), 400

        if loan_type not in LOAN_DURATION_DAYS:
            return jsonify({"error": "'loan_type' must be 1 (10 days), 2 (5 days), or 3 (2 days)."}), 400

        book = Book(
            title=title,
            author=author,
            year_published=year_published,
            category=category,
            loan_type=loan_type,
        )
        db.session.add(book)
        db.session.commit()
        return jsonify(book.to_dict()), 201

    @app.route("/api/books/<int:book_id>", methods=["PUT"])
    def update_book(book_id: int):
        book = db.session.get(Book, book_id)
        if not book:
            return jsonify({"error": "Book not found"}), 404

        data = request.get_json(silent=True) or {}
        if "title" in data and str(data["title"]).strip():
            book.title = str(data["title"]).strip()
        if "author" in data and str(data["author"]).strip():
            book.author = str(data["author"]).strip()
        if "category" in data and str(data["category"]).strip():
            book.category = str(data["category"]).strip()
        if "year_published" in data:
            try:
                book.year_published = int(data["year_published"])
            except (TypeError, ValueError):
                return jsonify({"error": "'year_published' must be an integer."}), 400
        if "loan_type" in data:
            try:
                loan_type = int(data["loan_type"])
            except (TypeError, ValueError):
                return jsonify({"error": "'loan_type' must be an integer."}), 400
            if loan_type not in LOAN_DURATION_DAYS:
                return jsonify({"error": "'loan_type' must be 1, 2, or 3."}), 400
            book.loan_type = loan_type

        db.session.commit()
        return jsonify(book.to_dict())

    @app.route("/api/books/<int:book_id>", methods=["DELETE"])
    def delete_book(book_id: int):
        book = db.session.get(Book, book_id)
        if not book:
            return jsonify({"error": "Book not found"}), 404
        if not book.is_available:
            return jsonify({"error": "Cannot delete a book that is currently loaned out."}), 409

        db.session.delete(book)
        db.session.commit()
        return jsonify({"message": "Book deleted successfully."})

    # ---------- CUSTOMERS API ----------
    @app.route("/api/customers", methods=["GET"])
    def list_customers():
        query_text = request.args.get("q", "").strip().lower()
        customers = Customer.query.order_by(Customer.id.desc()).all()
        if query_text:
            customers = [
                c for c in customers
                if query_text in c.name.lower()
                or query_text in c.city.lower()
                or query_text in (c.email or "").lower()
            ]
        return jsonify([c.to_dict() for c in customers])

    @app.route("/api/customers/<int:customer_id>", methods=["GET"])
    def get_customer(customer_id: int):
        customer = db.session.get(Customer, customer_id)
        if not customer:
            return jsonify({"error": "Customer not found"}), 404
        return jsonify(customer.to_dict())

    @app.route("/api/customers", methods=["POST"])
    def create_customer():
        data = request.get_json(silent=True) or {}
        name = (data.get("name") or "").strip()
        city = (data.get("city") or "").strip()
        email = (data.get("email") or "").strip() or None

        if not name or not city:
            return jsonify({"error": "Both 'name' and 'city' are required."}), 400

        try:
            age = int(data.get("age"))
        except (TypeError, ValueError):
            return jsonify({"error": "'age' must be an integer."}), 400

        if not (1 <= age <= 120):
            return jsonify({"error": "'age' must be between 1 and 120."}), 400

        customer = Customer(name=name, city=city, age=age, email=email)
        db.session.add(customer)
        db.session.commit()
        return jsonify(customer.to_dict()), 201

    @app.route("/api/customers/<int:customer_id>", methods=["PUT"])
    def update_customer(customer_id: int):
        customer = db.session.get(Customer, customer_id)
        if not customer:
            return jsonify({"error": "Customer not found"}), 404

        data = request.get_json(silent=True) or {}
        if "name" in data and str(data["name"]).strip():
            customer.name = str(data["name"]).strip()
        if "city" in data and str(data["city"]).strip():
            customer.city = str(data["city"]).strip()
        if "email" in data:
            customer.email = str(data["email"]).strip() or None
        if "age" in data:
            try:
                age = int(data["age"])
            except (TypeError, ValueError):
                return jsonify({"error": "'age' must be an integer."}), 400
            if not (1 <= age <= 120):
                return jsonify({"error": "'age' must be between 1 and 120."}), 400
            customer.age = age

        db.session.commit()
        return jsonify(customer.to_dict())

    @app.route("/api/customers/<int:customer_id>", methods=["DELETE"])
    def delete_customer(customer_id: int):
        customer = db.session.get(Customer, customer_id)
        if not customer:
            return jsonify({"error": "Customer not found"}), 404
        if customer.active_loans_count > 0:
            return jsonify({"error": "Cannot delete a customer with active loans."}), 409

        db.session.delete(customer)
        db.session.commit()
        return jsonify({"message": "Customer deleted successfully."})

    # ---------- LOANS API ----------
    @app.route("/api/loans", methods=["GET"])
    def list_loans():
        status_filter = request.args.get("status", "all").strip().lower()
        query_text = request.args.get("q", "").strip().lower()

        loans = Loan.query.order_by(Loan.id.desc()).all()
        if status_filter in ("active", "overdue", "returned"):
            loans = [l for l in loans if l.status == status_filter]
        if query_text:
            loans = [
                l for l in loans
                if query_text in (l.book.title.lower() if l.book else "")
                or query_text in (l.customer.name.lower() if l.customer else "")
            ]
        return jsonify([l.to_dict() for l in loans])

    @app.route("/api/loans", methods=["POST"])
    def create_loan():
        data = request.get_json(silent=True) or {}
        try:
            customer_id = int(data.get("customer_id"))
            book_id = int(data.get("book_id"))
        except (TypeError, ValueError):
            return jsonify({"error": "'customer_id' and 'book_id' must be valid integers."}), 400

        customer = db.session.get(Customer, customer_id)
        if not customer:
            return jsonify({"error": "Customer not found."}), 404

        book = db.session.get(Book, book_id)
        if not book:
            return jsonify({"error": "Book not found."}), 404

        if not book.is_available:
            return jsonify({"error": "This book is already checked out."}), 409

        loan_date_str = data.get("loan_date")
        if loan_date_str:
            try:
                loan_date = date.fromisoformat(loan_date_str)
            except ValueError:
                return jsonify({"error": "'loan_date' must be in YYYY-MM-DD format."}), 400
        else:
            loan_date = date.today()

        max_days = LOAN_DURATION_DAYS.get(book.loan_type, 10)
        due_date = loan_date + timedelta(days=max_days)

        loan = Loan(
            customer_id=customer.id,
            book_id=book.id,
            loan_date=loan_date,
            due_date=due_date,
        )
        db.session.add(loan)
        db.session.commit()
        return jsonify(loan.to_dict()), 201

    @app.route("/api/loans/<int:loan_id>/return", methods=["PUT"])
    def return_loan(loan_id: int):
        loan = db.session.get(Loan, loan_id)
        if not loan:
            return jsonify({"error": "Loan record not found."}), 404
        if loan.return_date is not None:
            return jsonify({"error": "This loan has already been returned."}), 409

        loan.return_date = date.today()
        db.session.commit()
        return jsonify(loan.to_dict())

    @app.route("/api/loans/<int:loan_id>", methods=["DELETE"])
    def delete_loan(loan_id: int):
        loan = db.session.get(Loan, loan_id)
        if not loan:
            return jsonify({"error": "Loan record not found."}), 404

        db.session.delete(loan)
        db.session.commit()
        return jsonify({"message": "Loan record deleted successfully."})

    with app.app_context():
        db.create_all()
        if not app.config.get("TESTING"):
            seed_sample_data()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
