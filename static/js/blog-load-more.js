document.addEventListener("DOMContentLoaded", () => {
    const button = document.getElementById("load-more-btn");
    const container = document.getElementById("articles-container");

    if (!button || !container) return;

    let loading = false;
    let nextPage = Number(button.dataset.page);
    let hasNext = Boolean(button.dataset.page);
    const showCard = (card, index = 0, animate = false) => {
        card.hidden = false;
        card.style.removeProperty("display");

        if (animate) {
            card.classList.add("fade-card");
            card.style.animationDelay = `${index * 100}ms`;
        }
    };

    const updateButtonText = () => {
        button.innerHTML =
            '<span>نمایش مقالات بیشتر</span>' +
            '<i class="bi bi-chevron-down" aria-hidden="true"></i>';
    };

    const syncButton = () => {
        if (hasNext) {
            button.disabled = false;
            updateButtonText();
        } else {
            button.remove();
        }
    };

    const fetchNextPage = async (page) => {
        const response = await fetch(`?page=${page}`, {
            headers: { "X-Requested-With": "XMLHttpRequest" }
        });

        if (!response.ok) {
            throw new Error(`Server Error: ${response.status}`);
        }

        const data = await response.json();
        const temp = document.createElement("div");
        temp.innerHTML = data.html;

        const newCards = [...temp.children];
        newCards.forEach((card) => container.appendChild(card));

        return {
            cards: newCards,
            hasNext: Boolean(data.has_next)
        };
    };

    syncButton();

    button.addEventListener("click", async () => {
        if (loading) return;

        loading = true;
        button.disabled = true;
        button.innerHTML =
            '<span class="spinner-border spinner-border-sm" aria-hidden="true"></span>' +
            '<span>در حال بارگذاری...</span>';

        try {
            const result = await fetchNextPage(nextPage);
            result.cards.forEach((card, index) => showCard(card, index, true));

            hasNext = result.hasNext;
            if (hasNext) {
                nextPage += 1;
                button.dataset.page = String(nextPage);
            } else {
                delete button.dataset.page;
            }

            syncButton();
        } catch (error) {
            console.error("Load More Error:", error);
            button.disabled = false;
            updateButtonText();
        } finally {
            loading = false;
        }
    });
});
