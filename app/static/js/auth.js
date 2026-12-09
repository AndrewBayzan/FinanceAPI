const authForm = document.querySelector("[data-auth-form]");

if (authForm) {
    const message = authForm.querySelector(".auth-message");
    const submitButton = authForm.querySelector('button[type="submit"]');

    authForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        message.classList.remove("is-visible");

        const formData = new FormData(authForm);
        const payload = Object.fromEntries(formData.entries());

        if (payload.password_confirm !== undefined) {
            if (payload.password !== payload.password_confirm) {
                message.textContent = "Пароли не совпадают.";
                message.classList.add("is-visible");
                return;
            }
            delete payload.password_confirm;
        }

        submitButton.disabled = true;

        try {
            const response = await fetch(authForm.dataset.endpoint, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                credentials: "same-origin",
                body: JSON.stringify(payload),
            });

            if (!response.ok) {
                const error = await response.json();
                if (response.status === 401) {
                    throw new Error("Неверная электронная почта или пароль.");
                }
                if (response.status === 409) {
                    throw new Error("Пользователь с таким именем или почтой уже зарегистрирован.");
                }
                if (response.status === 422) {
                    throw new Error("Проверьте корректность введённых данных.");
                }
                throw new Error(error.detail || "Не удалось выполнить запрос. Попробуйте ещё раз.");
            }

            window.location.assign("/dashboard/accounts");
        } catch (error) {
            console.error("Authentication request failed:", error);
            message.textContent = error instanceof Error
                ? error.message
                : "Не удалось связаться с сервером. Попробуйте ещё раз.";
            message.classList.add("is-visible");
            submitButton.disabled = false;
        }
    });
}
