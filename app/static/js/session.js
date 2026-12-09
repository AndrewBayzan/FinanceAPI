const guestActions = document.querySelector("[data-auth-guest]");
const authenticatedActions = document.querySelector("[data-authenticated]");
const userName = document.querySelector("[data-user-name]");
const logoutButton = document.querySelector("[data-logout]");

async function loadSession() {
    try {
        const response = await fetch("/users/me", {
            credentials: "same-origin",
        });

        if (response.status === 401) {
            return;
        }
        if (!response.ok) {
            throw new Error(`Session check failed with status ${response.status}`);
        }

        const user = await response.json();
        userName.textContent = user.username;
        guestActions.hidden = true;
        authenticatedActions.hidden = false;
    } catch (error) {
        console.error("Could not check the current session:", error);
    }
}

if (logoutButton) {
    logoutButton.addEventListener("click", async () => {
        logoutButton.disabled = true;

        try {
            const response = await fetch("/auth/logout", {
                method: "POST",
                credentials: "same-origin",
            });
            if (!response.ok) {
                throw new Error(`Logout failed with status ${response.status}`);
            }

            window.location.assign("/home");
        } catch (error) {
            console.error("Could not log out:", error);
            logoutButton.disabled = false;
        }
    });
}

if (guestActions && authenticatedActions && userName) {
    loadSession();
}
