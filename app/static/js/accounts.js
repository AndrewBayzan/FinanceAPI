const accountForm = document.querySelector("[data-account-form]");

if (accountForm) {
    const message = accountForm.querySelector(".account-form-message");
    const submitButton = accountForm.querySelector('button[type="submit"]');

    accountForm.addEventListener("submit", async (event) => {
        event.preventDefault();
        message.textContent = "";

        const formData = new FormData(accountForm);
        const payload = Object.fromEntries(formData.entries());

        submitButton.disabled = true;
        try {
            const response = await fetch("/accounts/", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                credentials: "same-origin",
                body: JSON.stringify(payload),
            });

            if (response.status === 401) {
                window.location.assign("/login");
                return;
            }
            if (!response.ok) {
                const error = await response.json();
                throw new Error(error.detail || "Не удалось создать счёт.");
            }

            window.location.reload();
        } catch (error) {
            console.error("Could not create account:", error);
            message.textContent = error instanceof Error
                ? error.message
                : "Не удалось связаться с сервером. Попробуйте ещё раз.";
            submitButton.disabled = false;
        }
    });
}
