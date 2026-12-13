let activeTab = "books";
let loanStatusFilter = "all";
let cachedBooks = [];
let cachedCustomers = [];

async function apiFetch(url, options = {}) {
    const res = await fetch(url, {
        headers: { "Content-Type": "application/json" },
        ...options,
    });
    const data = await res.json();
    if (!res.ok) {
        throw new Error(data.error || "Request failed");
    }
    return data;
}

function showToast(message, isError = false) {
    const el = document.getElementById("toast");
    el.textContent = message;
    el.className = isError ? "toast error" : "toast";
    setTimeout(() => el.classList.add("hidden"), 3000);
}

async function refreshAll() {
    try {
        await Promise.all([loadStats(), loadBooks(), loadLoans(), loadCustomers()]);
    } catch (err) {
        showToast(err.message, true);
    }
}

async function loadStats() {
    const stats = await apiFetch("/api/stats");
    document.getElementById("stat-total-books").textContent = stats.total_books;
    document.getElementById("stat-available-books").textContent = `${stats.available_books} available`;
    document.getElementById("stat-active-loans").textContent = stats.active_loans;
    document.getElementById("stat-overdue-loans").textContent = stats.overdue_loans;
    document.getElementById("stat-total-customers").textContent = stats.total_customers;
    document.getElementById("stat-returned-loans").textContent = `${stats.returned_loans} completed loans`;
}

async function loadBooks() {
    const q = activeTab === "books" ? document.getElementById("search-input").value.trim() : "";
    const books = await apiFetch(`/api/books${q ? `?q=${encodeURIComponent(q)}` : ""}`);
    cachedBooks = books;

    const tbody = document.getElementById("books-tbody");
    if (!books.length) {
        tbody.innerHTML = `<tr><td colspan="7" class="empty-state">No books found.</td></tr>`;
        return;
    }

    tbody.innerHTML = books.map(b => `
        <tr>
            <td><strong>${escapeHtml(b.title)}</strong></td>
            <td>${escapeHtml(b.author)}</td>
            <td>${escapeHtml(b.category)}</td>
            <td>${b.year_published}</td>
            <td>Type ${b.loan_type} (${b.max_loan_days}d)</td>
            <td>
                <span class="badge ${b.is_available ? "badge-available" : "badge-checked-out"}">
                    ${b.is_available ? "Available" : "Checked Out"}
                </span>
            </td>
            <td class="align-right">
                <button class="btn btn-secondary btn-sm" onclick="openBookModal(${b.id})">Edit</button>
                <button class="btn btn-danger btn-sm" onclick="deleteBook(${b.id})">Delete</button>
            </td>
        </tr>
    `).join("");
}

async function loadLoans() {
    const q = activeTab === "loans" ? document.getElementById("search-input").value.trim() : "";
    const params = new URLSearchParams({ status: loanStatusFilter });
    if (q) params.set("q", q);

    const loans = await apiFetch(`/api/loans?${params.toString()}`);
    const tbody = document.getElementById("loans-tbody");
    if (!loans.length) {
        tbody.innerHTML = `<tr><td colspan="7" class="empty-state">No loan records match this filter.</td></tr>`;
        return;
    }

    tbody.innerHTML = loans.map(l => `
        <tr>
            <td><strong>${escapeHtml(l.book_title)}</strong></td>
            <td>${escapeHtml(l.customer_name)}</td>
            <td>${l.loan_date}</td>
            <td>${l.due_date}</td>
            <td>${l.return_date || "—"}</td>
            <td><span class="badge badge-${l.status}">${capitalize(l.status)}</span></td>
            <td class="align-right">
                ${l.return_date ? "" : `<button class="btn btn-primary btn-sm" onclick="returnLoan(${l.id})">Mark Returned</button>`}
                <button class="btn btn-danger btn-sm" onclick="deleteLoan(${l.id})">Delete</button>
            </td>
        </tr>
    `).join("");
}

async function loadCustomers() {
    const q = activeTab === "customers" ? document.getElementById("search-input").value.trim() : "";
    const customers = await apiFetch(`/api/customers${q ? `?q=${encodeURIComponent(q)}` : ""}`);
    cachedCustomers = customers;

    const tbody = document.getElementById("customers-tbody");
    if (!customers.length) {
        tbody.innerHTML = `<tr><td colspan="6" class="empty-state">No members found.</td></tr>`;
        return;
    }

    tbody.innerHTML = customers.map(c => `
        <tr>
            <td><strong>${escapeHtml(c.name)}</strong></td>
            <td>${escapeHtml(c.city)}</td>
            <td>${c.age}</td>
            <td>${escapeHtml(c.email || "—")}</td>
            <td>${c.active_loans_count}</td>
            <td class="align-right">
                <button class="btn btn-secondary btn-sm" onclick="openCustomerModal(${c.id})">Edit</button>
                <button class="btn btn-danger btn-sm" onclick="deleteCustomer(${c.id})">Delete</button>
            </td>
        </tr>
    `).join("");
}

function switchTab(tab) {
    activeTab = tab;
    document.querySelectorAll(".tab").forEach(btn => btn.classList.toggle("active", btn.dataset.tab === tab));
    document.querySelectorAll(".tab-content").forEach(el => el.classList.add("hidden"));
    document.getElementById(`tab-${tab}`).classList.remove("hidden");
    document.getElementById("loan-filters").classList.toggle("hidden", tab !== "loans");

    const placeholders = {
        books: "Search books by title, author, or category...",
        loans: "Search loans by book or member...",
        customers: "Search members by name, city, or email...",
    };
    const input = document.getElementById("search-input");
    input.value = "";
    input.placeholder = placeholders[tab];
    handleSearch();
}

function setLoanFilter(status) {
    loanStatusFilter = status;
    document.querySelectorAll(".pill").forEach(btn => btn.classList.toggle("active", btn.dataset.status === status));
    loadLoans();
}

function handleSearch() {
    if (activeTab === "books") loadBooks();
    else if (activeTab === "loans") loadLoans();
    else loadCustomers();
}

function closeModals() {
    document.querySelectorAll(".modal").forEach(m => m.classList.add("hidden"));
}

function openBookModal(bookId = null) {
    document.getElementById("book-form").reset();
    document.getElementById("book-id").value = "";
    document.getElementById("book-modal-title").textContent = bookId ? "Edit Book" : "Add Book";

    if (bookId) {
        const book = cachedBooks.find(b => b.id === bookId);
        if (book) {
            document.getElementById("book-id").value = book.id;
            document.getElementById("book-title").value = book.title;
            document.getElementById("book-author").value = book.author;
            document.getElementById("book-category").value = book.category;
            document.getElementById("book-year").value = book.year_published;
            document.getElementById("book-loan-type").value = book.loan_type;
        }
    }
    document.getElementById("book-modal").classList.remove("hidden");
}

async function submitBook(event) {
    event.preventDefault();
    const id = document.getElementById("book-id").value;
    const payload = {
        title: document.getElementById("book-title").value,
        author: document.getElementById("book-author").value,
        category: document.getElementById("book-category").value,
        year_published: Number(document.getElementById("book-year").value),
        loan_type: Number(document.getElementById("book-loan-type").value),
    };

    try {
        await apiFetch(id ? `/api/books/${id}` : "/api/books", {
            method: id ? "PUT" : "POST",
            body: JSON.stringify(payload),
        });
        closeModals();
        showToast(id ? "Book updated." : "Book added to catalog.");
        refreshAll();
    } catch (err) {
        showToast(err.message, true);
    }
}

async function deleteBook(id) {
    if (!confirm("Delete this book from the catalog?")) return;
    try {
        await apiFetch(`/api/books/${id}`, { method: "DELETE" });
        showToast("Book deleted.");
        refreshAll();
    } catch (err) {
        showToast(err.message, true);
    }
}

function openCustomerModal(customerId = null) {
    document.getElementById("customer-form").reset();
    document.getElementById("customer-id").value = "";
    document.getElementById("customer-modal-title").textContent = customerId ? "Edit Member" : "Add Member";

    if (customerId) {
        const c = cachedCustomers.find(item => item.id === customerId);
        if (c) {
            document.getElementById("customer-id").value = c.id;
            document.getElementById("customer-name").value = c.name;
            document.getElementById("customer-city").value = c.city;
            document.getElementById("customer-age").value = c.age;
            document.getElementById("customer-email").value = c.email || "";
        }
    }
    document.getElementById("customer-modal").classList.remove("hidden");
}

async function submitCustomer(event) {
    event.preventDefault();
    const id = document.getElementById("customer-id").value;
    const payload = {
        name: document.getElementById("customer-name").value,
        city: document.getElementById("customer-city").value,
        age: Number(document.getElementById("customer-age").value),
        email: document.getElementById("customer-email").value,
    };

    try {
        await apiFetch(id ? `/api/customers/${id}` : "/api/customers", {
            method: id ? "PUT" : "POST",
            body: JSON.stringify(payload),
        });
        closeModals();
        showToast(id ? "Member updated." : "Member registered.");
        refreshAll();
    } catch (err) {
        showToast(err.message, true);
    }
}

async function deleteCustomer(id) {
    if (!confirm("Delete this member?")) return;
    try {
        await apiFetch(`/api/customers/${id}`, { method: "DELETE" });
        showToast("Member deleted.");
        refreshAll();
    } catch (err) {
        showToast(err.message, true);
    }
}

async function openLoanModal() {
    try {
        const [availableBooks, customers] = await Promise.all([
            apiFetch("/api/books?available=true"),
            apiFetch("/api/customers"),
        ]);

        const bookSelect = document.getElementById("loan-book");
        const customerSelect = document.getElementById("loan-customer");

        if (!availableBooks.length) {
            showToast("All books are currently checked out.", true);
            return;
        }
        if (!customers.length) {
            showToast("Add at least one member before issuing a loan.", true);
            return;
        }

        customerSelect.innerHTML = customers.map(c =>
            `<option value="${c.id}">${escapeHtml(c.name)} (${escapeHtml(c.city)})</option>`
        ).join("");

        bookSelect.innerHTML = availableBooks.map(b =>
            `<option value="${b.id}">${escapeHtml(b.title)} — ${b.max_loan_days} days max</option>`
        ).join("");

        document.getElementById("loan-modal").classList.remove("hidden");
    } catch (err) {
        showToast(err.message, true);
    }
}

async function submitLoan(event) {
    event.preventDefault();
    const payload = {
        customer_id: Number(document.getElementById("loan-customer").value),
        book_id: Number(document.getElementById("loan-book").value),
    };

    try {
        await apiFetch("/api/loans", {
            method: "POST",
            body: JSON.stringify(payload),
        });
        closeModals();
        showToast("Loan issued.");
        refreshAll();
    } catch (err) {
        showToast(err.message, true);
    }
}

async function returnLoan(id) {
    try {
        await apiFetch(`/api/loans/${id}/return`, { method: "PUT" });
        showToast("Book marked as returned.");
        refreshAll();
    } catch (err) {
        showToast(err.message, true);
    }
}

async function deleteLoan(id) {
    if (!confirm("Remove this loan record?")) return;
    try {
        await apiFetch(`/api/loans/${id}`, { method: "DELETE" });
        showToast("Loan record deleted.");
        refreshAll();
    } catch (err) {
        showToast(err.message, true);
    }
}

function capitalize(str) {
    return str.charAt(0).toUpperCase() + str.slice(1);
}

function escapeHtml(text) {
    return String(text)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
}

document.addEventListener("DOMContentLoaded", refreshAll);
