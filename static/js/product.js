const statusNode = document.getElementById("product-status");
const contentNode = document.getElementById("product-content");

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

async function loadProduct() {
    try {
        const response = await fetch(`/product/${window.BOOK_ID}`);
        const data = await response.json();

        if (!response.ok) throw new Error(data.error || "Книга не найдена");

        const book = data.book;
        document.title = `${book.title} — Book Database`;

        document.getElementById("product-title").textContent = book.title;
        document.getElementById("product-authors").textContent =
            book.authors || "Автор не указан";
        document.getElementById("product-publisher").textContent =
            book.publisher || "Не указано";
        document.getElementById("product-year").textContent =
            book.publication_year ?? "Не указан";
        document.getElementById("product-pages").textContent =
            book.pages ?? "Не указано";
        document.getElementById("product-isbn").textContent =
            book.isbn || "Не указан";

        const description = document.getElementById("product-description");
        description.textContent = book.description || "Описание отсутствует.";

        const image = document.getElementById("product-image");
        if (book.image_url) {
            image.src = book.image_url;
            image.hidden = false;
            image.onerror = () => { image.hidden = true; };
        } else {
            image.hidden = true;
        }

        const offersNode = document.getElementById("offers-list");
        document.getElementById("offers-count").textContent =
            `Всего: ${data.offers.length}`;

        if (!data.offers.length) {
            offersNode.innerHTML = `<p class="muted">Предложения магазинов не найдены.</p>`;
        } else {
            offersNode.innerHTML = data.offers.map((offer) => `
                <article class="offer-row">
                    <div>
                        <h3>${escapeHtml(offer.source)}</h3>
                        <p class="offer-url">${escapeHtml(offer.source_url || "Ссылка отсутствует")}</p>
                    </div>
                    <strong class="offer-price">${formatPrice(offer.price)}</strong>
                    ${offer.source_url
                        ? `<a class="offer-link" href="${escapeHtml(offer.source_url)}" target="_blank" rel="noopener noreferrer">Перейти в магазин ↗</a>`
                        : ""}
                </article>
            `).join("");
        }

        statusNode.hidden = true;
        contentNode.hidden = false;
    } catch (error) {
        statusNode.textContent = error.message || "Не удалось загрузить книгу.";
    }
}

loadProduct();
