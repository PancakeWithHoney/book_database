const form = document.getElementById("search-form");
const input = document.getElementById("search-input");
const resultsNode = document.getElementById("results");
const statusNode = document.getElementById("status");
const countNode = document.getElementById("results-count");
const headingNode = document.getElementById("results-heading");

function escapeHtml(value) {
    return String(value ?? "").replace(/[&<>"']/g, (char) => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;"
    })[char]);
}

function formatPrice(value) {
    if (value === null || value === undefined) return "Цена не указана";
    return new Intl.NumberFormat("ru-RU", {
        style: "currency",
        currency: "RUB",
        maximumFractionDigits: 2
    }).format(value);
}

function renderBooks(books) {
    resultsNode.innerHTML = "";

    if (!books.length) {
        statusNode.textContent = "Ничего не найдено. Попробуйте изменить запрос.";
        statusNode.hidden = false;
        return;
    }

    statusNode.hidden = true;

    resultsNode.innerHTML = books.map((book) => {
        const image = book.image_url
            ? `<img src="${escapeHtml(book.image_url)}" alt="" loading="lazy" onerror="this.style.display='none'">`
            : `<div class="cover-placeholder">Нет<br>обложки</div>`;

        return `
            <article class="book-card">
                <a class="book-cover-link" href="/book/${book.id}">
                    ${image}
                </a>
                <div class="book-card-body">
                    <a class="book-title" href="/book/${book.id}">${escapeHtml(book.title)}</a>
                    <p class="book-author">${escapeHtml(book.authors || "Автор не указан")}</p>
                    <p class="book-price">${formatPrice(book.min_price)}</p>
                    <p class="book-meta">${book.offers_count} предложений</p>
                </div>
            </article>
        `;
    }).join("");
}

async function searchBooks(query = "") {
    statusNode.hidden = false;
    statusNode.textContent = "Выполняется поиск…";
    resultsNode.innerHTML = "";
    headingNode.textContent = query ? "Результаты поиска" : "Книги в каталоге";

    try {
        const response = await fetch(`/search?q=${encodeURIComponent(query)}`);
        const data = await response.json();

        if (!response.ok) throw new Error(data.error || "Ошибка поиска");

        countNode.textContent = `Найдено: ${data.count}`;
        renderBooks(data.results);
    } catch (error) {
        statusNode.textContent = error.message || "Не удалось загрузить книги.";
        statusNode.hidden = false;
        countNode.textContent = "";
    }
}

form.addEventListener("submit", (event) => {
    event.preventDefault();
    searchBooks(input.value.trim());
});

searchBooks();
