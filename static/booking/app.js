const form = document.querySelector("#guest-form");
const messageInput = document.querySelector("#guest-message");
const answerElement = document.querySelector("#ai-answer");
const responsePanel = document.querySelector("#response-panel");
const submitButton = form.querySelector("button[type='submit']");
const statusPill = document.querySelector("#status-pill");
const statusOptions = document.querySelectorAll(".status-option");

function renderAnswer(text) {
    answerElement.replaceChildren();
    const urlPattern = /(https?:\/\/[^\s]+)/g;
    text.split(urlPattern).forEach((part) => {
        if (part.match(urlPattern)) {
            const link = document.createElement("a");
            link.href = part;
            link.target = "_blank";
            link.rel = "noopener noreferrer";
            link.textContent = part;
            answerElement.appendChild(link);
        } else {
            answerElement.appendChild(document.createTextNode(part));
        }
    });
}

statusOptions.forEach((option) => {
    option.addEventListener("change", () => {
        statusOptions.forEach((item) => item.classList.remove("active"));
        option.classList.add("active");

        const received = option.querySelector("input").value === "true";
        statusPill.className = `status-pill ${received ? "status-received" : "status-missing"}`;
        statusPill.textContent = received ? "Получен" : "Не получен";
        messageInput.value = received ? "Что мне делать дальше?" : "Как мне заселиться?";
    });
});

document.querySelectorAll("[data-message]").forEach((button) => {
    button.addEventListener("click", () => {
        messageInput.value = button.dataset.message;
        messageInput.focus();
    });
});

form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const message = messageInput.value.trim();
    if (!message) {
        messageInput.focus();
        return;
    }

    const passportReceived = document.querySelector("input[name='passport']:checked").value === "true";
    const csrfToken = form.querySelector("input[name='csrfmiddlewaretoken']").value;

    submitButton.disabled = true;
    submitButton.classList.add("loading");
    responsePanel.classList.remove("error", "has-answer");
    responsePanel.classList.add("loading");
    renderAnswer("Готовим ответ…");

    try {
        const response = await fetch("/api/answer/", {
            method: "POST",
            headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken },
            body: JSON.stringify({ message, passport_received: passportReceived }),
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Не удалось получить ответ.");
        responsePanel.classList.add("has-answer");
        renderAnswer(data.answer);
    } catch (error) {
        responsePanel.classList.add("error");
        renderAnswer(error.message || "Произошла ошибка. Попробуйте ещё раз.");
    } finally {
        responsePanel.classList.remove("loading");
        submitButton.disabled = false;
        submitButton.classList.remove("loading");
    }
});
