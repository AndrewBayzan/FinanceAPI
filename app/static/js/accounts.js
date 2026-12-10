async function submitJsonForm(form, url, payload, method = "POST") {
    const message = form.querySelector(".dialog-message, .account-form-message");
    const submitButton = form.querySelector('button[type="submit"]');
    message.textContent = "";

    for (const input of form.querySelectorAll("[data-finance-amount]")) {
        const normalizedAmount = window.FinanceAmount.normalize(input.value);
        const minimum = Number(input.dataset.minValue);
        if (!normalizedAmount && !input.required && minimum === 0) {
            payload[input.name] = "0";
            continue;
        }
        if (!normalizedAmount || Number(normalizedAmount) < minimum) {
            input.setCustomValidity(`Введите сумму не меньше ${minimum}.`);
            input.reportValidity();
            return;
        }
        input.setCustomValidity("");
        payload[input.name] = normalizedAmount;
    }

    submitButton.disabled = true;

    try {
        const response = await fetch(url, {
            method,
            headers: { "Content-Type": "application/json" },
            credentials: "same-origin",
            body: JSON.stringify(payload),
        });

        if (response.status === 401) {
            window.location.assign("/login");
            return;
        }
        if (!response.ok) {
            if (response.status === 400) {
                const error = await response.json();
                if (error.detail === "Transfer transaction category cannot be changed") {
                    throw new Error("Категорию перевода нельзя изменить.");
                }
                if (error.detail === "Update the transfer instead of an individual transfer transaction") {
                    throw new Error("Измените перевод через историю переводов.");
                }
                if (error.detail === "Invalid transfer") {
                    throw new Error("Перевод приведёт к отрицательному балансу одного из счетов.");
                }
                if (error.detail === "Invalid commission") {
                    throw new Error("Укажите счёт списания комиссии или установите комиссию в ноль.");
                }
                throw new Error(typeof error.detail === "string"
                    ? error.detail
                    : "Проверьте выбранные счета и параметры операции.");
            }
            if (response.status === 404) {
                throw new Error("Счёт или категория не найдены.");
            }
            if (response.status === 409) {
                throw new Error("Счёт с таким названием уже существует.");
            }
            if (response.status === 422) {
                throw new Error("Проверьте корректность заполненных полей.");
            }

            const error = await response.json();
            throw new Error(typeof error.detail === "string"
                ? error.detail
                : "Не удалось выполнить операцию. Попробуйте ещё раз.");
        }

        window.location.reload();
    } catch (error) {
        console.error("Could not submit account operation:", error);
        message.textContent = error instanceof Error
            ? error.message
            : "Не удалось связаться с сервером. Попробуйте ещё раз.";
        submitButton.disabled = false;
    }
}

document.querySelectorAll("[data-open-dialog]").forEach((button) => {
    button.addEventListener("click", () => {
        document.getElementById(button.dataset.openDialog)?.showModal();
    });
});

document.querySelectorAll("[data-close-dialog]").forEach((button) => {
    button.addEventListener("click", () => {
        button.closest("dialog").close();
    });
});

document.querySelectorAll(".action-dialog").forEach((dialog) => {
    dialog.addEventListener("click", (event) => {
        if (event.target === dialog) {
            dialog.close();
        }
    });
});

const transactionForm = document.querySelector("[data-transaction-form]");
if (transactionForm) {
    const typeSelect = transactionForm.querySelector("[data-transaction-type]");
    const categorySelect = transactionForm.querySelector("[data-transaction-category]");
    const categoryOptions = Array.from(categorySelect.querySelectorAll("option[data-type]"));
    const transactionDialog = transactionForm.closest("dialog");
    const transactionTitle = transactionDialog.querySelector("#transaction-dialog-title");
    const transactionSubmit = transactionForm.querySelector('button[type="submit"]');

    function updateTransactionCategories() {
        const transactionType = typeSelect.value;
        let selectedCategoryAvailable = false;

        categoryOptions.forEach((option) => {
            const isAvailable = option.dataset.type === transactionType;
            option.hidden = !isAvailable;
            option.disabled = !isAvailable;
            if (isAvailable && option.value === categorySelect.value) {
                selectedCategoryAvailable = true;
            }
        });

        if (!selectedCategoryAvailable) {
            categorySelect.value = "";
        }
    }

    function resetTransactionForm() {
        categorySelect.disabled = false;
        categorySelect.querySelectorAll("[data-transfer-category-option]").forEach((option) => {
            option.remove();
        });
        transactionForm.reset();
        delete transactionForm.dataset.transactionId;
        transactionTitle.textContent = "Новая транзакция";
        transactionSubmit.textContent = "Создать транзакцию";
        transactionForm.querySelector(".dialog-message").textContent = "";
        transactionForm.querySelectorAll("input").forEach((input) => {
            input.setCustomValidity("");
            if (input.matches("[data-finance-amount]")) {
                input.value = window.FinanceAmount.format(input.value);
            }
        });
        updateTransactionCategories();
    }

    typeSelect.addEventListener("change", updateTransactionCategories);
    updateTransactionCategories();

    transactionDialog.addEventListener("close", resetTransactionForm);
    document.querySelectorAll('[data-open-dialog="transaction-dialog"]').forEach((button) => {
        button.addEventListener("click", resetTransactionForm);
    });

    document.querySelectorAll("[data-edit-transaction]").forEach((button) => {
        button.addEventListener("click", () => {
            resetTransactionForm();
            transactionForm.dataset.transactionId = button.dataset.transactionId;
            transactionForm.elements.namedItem("account_id").value = button.dataset.accountId;
            typeSelect.value = button.dataset.type;
            updateTransactionCategories();
            if (button.dataset.isTransfer === "true") {
                const transferCategory = new Option(
                    button.dataset.categoryName,
                    button.dataset.categoryId,
                );
                transferCategory.dataset.transferCategoryOption = "";
                categorySelect.add(transferCategory);
                categorySelect.value = button.dataset.categoryId;
                categorySelect.disabled = true;
            } else {
                categorySelect.value = button.dataset.categoryId;
            }
            transactionForm.elements.namedItem("amount").value =
                window.FinanceAmount.format(button.dataset.amount);
            transactionForm.elements.namedItem("description").value =
                button.dataset.description;
            transactionTitle.textContent = "Редактировать транзакцию";
            transactionSubmit.textContent = "Сохранить изменения";
            transactionDialog.showModal();
        });
    });

    transactionForm.addEventListener("submit", (event) => {
        event.preventDefault();
        const formData = new FormData(transactionForm);
        const payload = Object.fromEntries(formData.entries());
        payload.account_id = Number(payload.account_id);
        if (payload.category_id !== undefined) {
            payload.category_id = Number(payload.category_id);
        }
        const accountId = payload.account_id;
        delete payload.account_id;
        const transactionId = transactionForm.dataset.transactionId;

        submitJsonForm(
            transactionForm,
            transactionId
                ? `/transactions/${encodeURIComponent(transactionId)}?account_id=${encodeURIComponent(accountId)}`
                : `/transactions/?account_id=${encodeURIComponent(accountId)}`,
            payload,
            transactionId ? "PATCH" : "POST",
        );
    });
}

async function deleteResource(button, url, confirmation, successRedirect) {
    if (!window.confirm(confirmation)) {
        return;
    }

    button.disabled = true;
    try {
        const response = await fetch(url, {
            method: "DELETE",
            credentials: "same-origin",
        });
        if (response.status === 401) {
            window.location.assign("/login");
            return;
        }
        if (!response.ok) {
            const error = await response.json();
            throw new Error(typeof error.detail === "string"
                ? error.detail
                : "Не удалось удалить запись. Попробуйте ещё раз.");
        }
        if (successRedirect) {
            window.location.assign(successRedirect);
        } else {
            window.location.reload();
        }
    } catch (error) {
        console.error("Could not delete finance resource:", error);
        window.alert(error instanceof Error
            ? error.message
            : "Не удалось связаться с сервером. Попробуйте ещё раз.");
        button.disabled = false;
    }
}

document.querySelectorAll("[data-delete-account]").forEach((button) => {
    button.addEventListener("click", () => {
        deleteResource(
            button,
            `/accounts/${encodeURIComponent(button.dataset.accountId)}`,
            `Удалить счёт «${button.dataset.accountName}»? Все его транзакции и переводы будут удалены целиком, включая операции на счетах-корреспондентах.`,
            "/dashboard/accounts",
        );
    });
});

document.querySelectorAll("[data-delete-transaction]").forEach((button) => {
    button.addEventListener("click", () => {
        deleteResource(
            button,
            `/transactions/${encodeURIComponent(button.dataset.transactionId)}?account_id=${encodeURIComponent(button.dataset.accountId)}`,
            "Удалить эту транзакцию? Это действие нельзя отменить.",
        );
    });
});

document.querySelectorAll("[data-delete-transfer]").forEach((button) => {
    button.addEventListener("click", () => {
        deleteResource(
            button,
            `/transfers/${encodeURIComponent(button.dataset.transferId)}`,
            `Удалить перевод «${button.dataset.sourceName} → ${button.dataset.destinationName}»? Связанные транзакции на обоих счетах также будут удалены.`,
        );
    });
});

const transferForm = document.querySelector("[data-transfer-form]");
if (transferForm) {
    const commissionInput = transferForm.querySelector("[data-commission]");
    const commissionSource = transferForm.querySelector("[data-commission-source]");

    function updateCommissionSourceRequirement() {
        const commission = Number(
            window.FinanceAmount.normalize(commissionInput.value || "0"),
        );
        commissionSource.required = commission > 0;
        if (commission === 0) {
            commissionSource.value = "";
        }
    }

    commissionInput.addEventListener("input", updateCommissionSourceRequirement);
    updateCommissionSourceRequirement();

    transferForm.addEventListener("submit", (event) => {
        event.preventDefault();
        const formData = new FormData(transferForm);
        const payload = Object.fromEntries(formData.entries());
        payload.source_account_id = Number(payload.source_account_id);
        payload.destination_account_id = Number(payload.destination_account_id);
        payload.commission_source = Number(
            window.FinanceAmount.normalize(payload.commission),
        ) > 0
            ? payload.commission_source
            : null;

        if (payload.source_account_id === payload.destination_account_id) {
            const message = transferForm.querySelector(".dialog-message");
            message.textContent = "Выберите разные счета для перевода.";
            return;
        }

        submitJsonForm(transferForm, "/transfers/", payload);
    });
}

const transferEditForm = document.querySelector("[data-transfer-edit-form]");
if (transferEditForm) {
    const transferEditDialog = transferEditForm.closest("dialog");
    const commissionInput = transferEditForm.querySelector("[data-commission]");
    const commissionSource = transferEditForm.querySelector("[data-commission-source]");

    function updateEditCommissionSourceRequirement() {
        const commission = Number(
            window.FinanceAmount.normalize(commissionInput.value || "0"),
        );
        commissionSource.required = commission > 0;
        if (commission === 0) {
            commissionSource.value = "";
        }
    }

    commissionInput.addEventListener("input", updateEditCommissionSourceRequirement);
    transferEditDialog.addEventListener("close", () => {
        delete transferEditForm.dataset.transferId;
        transferEditForm.reset();
        transferEditForm.querySelector(".dialog-message").textContent = "";
        transferEditForm.querySelectorAll("[data-finance-amount]").forEach((input) => {
            input.setCustomValidity("");
        });
        updateEditCommissionSourceRequirement();
    });

    document.querySelectorAll("[data-edit-transfer]").forEach((button) => {
        button.addEventListener("click", () => {
            transferEditForm.dataset.transferId = button.dataset.transferId;
            transferEditForm.elements.namedItem("transfer_amount").value =
                window.FinanceAmount.format(button.dataset.transferAmount);
            commissionInput.value = window.FinanceAmount.format(
                button.dataset.transferCommission,
            );
            commissionSource.value = button.dataset.transferCommissionSource;
            transferEditForm.querySelector(".dialog-message").textContent = "";
            updateEditCommissionSourceRequirement();
            transferEditDialog.showModal();
        });
    });

    transferEditForm.addEventListener("submit", (event) => {
        event.preventDefault();
        const payload = Object.fromEntries(new FormData(transferEditForm).entries());
        payload.commission_source = Number(
            window.FinanceAmount.normalize(payload.commission),
        ) > 0
            ? payload.commission_source
            : null;
        submitJsonForm(
            transferEditForm,
            `/transfers/${encodeURIComponent(transferEditForm.dataset.transferId)}`,
            payload,
            "PATCH",
        );
    });
}

const accountForm = document.querySelector("[data-account-form]");
if (accountForm) {
    accountForm.addEventListener("submit", (event) => {
        event.preventDefault();
        const payload = Object.fromEntries(new FormData(accountForm).entries());
        submitJsonForm(accountForm, "/accounts/", payload);
    });
}

const accountEditForm = document.querySelector("[data-account-edit-form]");
if (accountEditForm) {
    const accountEditDialog = accountEditForm.closest("dialog");
    const accountNameInput = accountEditForm.elements.namedItem("name");
    const initialBalanceInput = accountEditForm.elements.namedItem("initial_balance");

    document.querySelectorAll("[data-edit-account]").forEach((button) => {
        button.addEventListener("click", () => {
            accountEditForm.dataset.accountId = button.dataset.accountId;
            accountNameInput.value = button.dataset.accountName;
            initialBalanceInput.value = window.FinanceAmount.format(
                button.dataset.accountInitialBalance,
            );
            accountEditForm.querySelector(".dialog-message").textContent = "";
            accountEditDialog.showModal();
        });
    });

    accountEditForm.addEventListener("submit", (event) => {
        event.preventDefault();
        const payload = Object.fromEntries(new FormData(accountEditForm).entries());
        submitJsonForm(
            accountEditForm,
            `/accounts/${encodeURIComponent(accountEditForm.dataset.accountId)}`,
            payload,
            "PATCH",
        );
    });
}
