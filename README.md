# BiblioFlow — Library Inventory & Lending Management Platform

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Flask](https://img.shields.io/badge/Flask-REST%20API-black)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-SQLite-green)
![Tests](https://img.shields.io/badge/Tests-Unit%20Tested-brightgreen)

**BiblioFlow** is a full-stack library inventory and lending management platform built with **Python (Flask)**, **SQLAlchemy (SQLite)**, and a lightweight **Vanilla JavaScript** dashboard. Originally developed as part of my studies at **John Bryce**, it focuses on relational data modeling, RESTful API design, automated lending-policy enforcement, and real-time overdue tracking.

## Key Features

- **Relational Data Model:** Normalized `Book`, `Customer`, and `Loan` tables with foreign-key constraints and ORM relationships.
- **Full CRUD REST API:** Clean JSON endpoints for books, members, and loans with input validation and standard HTTP status codes (`200`, `201`, `400`, `404`, `409`).
- **Automated Lending Rules:** Automatically calculates due dates based on book loan tiers (Type 1: 10 days, Type 2: 5 days, Type 3: 2 days) and flags overdue loans dynamically.
- **Data Integrity Guards:** Prevents double-loaning checked-out books and blocks deletion of books or members with active loans (`409 Conflict`).
- **Interactive Dashboard:** Single-page web UI with live KPI metrics, instant search, status filtering (`All`, `Active`, `Overdue`, `Returned`), and modal workflows.
- **Automated Test Suite:** Isolated in-memory SQLite test suite verifying CRUD operations, conflict rules, due-date logic, and analytics endpoints.

## Data Model & Lending Policy

| Table | Key Columns | Purpose |
| :--- | :--- | :--- |
| `books` | `id`, `title`, `author`, `year_published`, `category`, `loan_type` | Stores catalog inventory and lending tier (`1` = 10d, `2` = 5d, `3` = 2d) |
| `customers` | `id`, `name`, `city`, `age`, `email` | Stores registered library members |
| `loans` | `id`, `customer_id` (FK), `book_id` (FK), `loan_date`, `due_date`, `return_date` | Tracks active, overdue, and returned lending transactions |

## REST API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/stats` | Returns live inventory, active loan, overdue, and member KPIs |
| `GET` | `/api/books` | Lists books (supports `?q=` search and `?available=true\|false`) |
| `POST` | `/api/books` | Adds a new book to the catalog |
| `PUT` | `/api/books/<id>` | Updates an existing book |
| `DELETE` | `/api/books/<id>` | Deletes a book (blocked if currently checked out) |
| `GET` | `/api/customers` | Lists registered members (supports `?q=` search) |
| `POST` | `/api/customers` | Registers a new member |
| `PUT` | `/api/customers/<id>` | Updates member details |
| `DELETE` | `/api/customers/<id>` | Deletes a member (blocked if they have active loans) |
| `GET` | `/api/loans` | Lists loans (supports `?status=active\|overdue\|returned` and `?q=`) |
| `POST` | `/api/loans` | Issues a loan and auto-calculates `due_date` |
| `PUT` | `/api/loans/<id>/return` | Marks a loan as returned and restores book availability |
| `DELETE` | `/api/loans/<id>` | Deletes a loan record |

## Project Structure

```text
biblioflow-library-platform/
├── app.py                  # Flask app factory, SQLAlchemy models, REST API, & seed data
├── requirements.txt        # Python dependencies
├── .gitignore              # Git ignore rules (DB files, cache, venv)
├── README.md               # Project documentation
├── templates/
│   └── index.html          # Single-page management dashboard
├── static/
│   ├── style.css           # Responsive UI styles
│   └── app.js              # Fetch API client & UI interactions
└── tests/
    └── test_api.py         # Automated API & business-logic tests
```

## Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/<your-username>/biblioflow-library-platform.git
cd biblioflow-library-platform

# 2. Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the application (auto-seeds sample data on first launch)
python app.py
```

Open `http://127.0.0.1:5000` in your browser to use the dashboard.

## Running Tests

```bash
python -m unittest discover -s tests -v
```
