function formatFinanceAmount(value) {
    let cleaned = value.replace(/\s/g, "").replace(/[^\d.,]/g, "");
    const commaIndex = cleaned.lastIndexOf(",");
    const dotIndex = cleaned.lastIndexOf(".");
    const decimalIndex = Math.max(commaIndex, dotIndex);
    const hasDecimal = decimalIndex >= 0;
    let integerPart = hasDecimal
        ? cleaned.slice(0, decimalIndex).replace(/[.,]/g, "")
        : cleaned;
    let fractionPart = hasDecimal
        ? cleaned.slice(decimalIndex + 1).replace(/[.,]/g, "").slice(0, 2)
        : "";

    integerPart = integerPart.replace(/\D/g, "").replace(/^0+(?=\d)/, "");
    fractionPart = fractionPart.replace(/\D/g, "");

    if (!integerPart && (cleaned || hasDecimal)) {
        integerPart = "0";
    }

    const groupedInteger = integerPart.replace(/\B(?=(\d{3})+(?!\d))/g, " ");
    return groupedInteger + (hasDecimal ? `,${fractionPart}` : "");
}

function amountCaretPosition(value, tokenCount) {
    let position = 0;
    let tokens = 0;
    while (position < value.length && tokens < tokenCount) {
        if (/[\d,]/.test(value[position])) {
            tokens += 1;
        }
        position += 1;
    }
    return position;
}

function attachFinanceAmountFormatting(input) {
    input.addEventListener("input", () => {
        const oldValue = input.value;
        const oldCaret = input.selectionStart || oldValue.length;
        const tokenCount = (oldValue.slice(0, oldCaret).match(/[\d.,]/g) || []).length;
        input.value = formatFinanceAmount(oldValue);
        input.setSelectionRange(
            amountCaretPosition(input.value, tokenCount),
            amountCaretPosition(input.value, tokenCount),
        );
        input.setCustomValidity("");
    });

    input.addEventListener("blur", () => {
        input.value = formatFinanceAmount(input.value).replace(/,$/, "");
    });

    input.value = formatFinanceAmount(input.value);
}

document.querySelectorAll("[data-finance-amount]").forEach(attachFinanceAmountFormatting);

window.FinanceAmount = {
    format(value) {
        return formatFinanceAmount(String(value));
    },
    normalize(value) {
        return formatFinanceAmount(value)
            .replace(/\s/g, "")
            .replace(",", ".")
            .replace(/\.$/, "");
    },
};
