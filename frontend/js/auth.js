
const loginForm = document.getElementById("loginForm");
const registerForm = document.getElementById("registerForm");

function showMessage(message, type = "error") {
    const messageBox = document.getElementById("message");

    if (!messageBox) return;

    messageBox.textContent = message;
    messageBox.className = `message ${type}`;
}

function setLoading(button, loading, text) {
    button.disabled = loading;
    button.textContent = loading ? "Memproses..." : text;
}

// LOGIN
if (loginForm) {
    loginForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const button = document.getElementById("loginButton");
        const email = document.getElementById("email").value.trim();
        const password = document.getElementById("password").value;

        setLoading(button, true, "Masuk");

        try {
            const result = await apiRequest("/login", {
                method: "POST",
                body: JSON.stringify({
                    email,
                    password
                })
            });

            if (!result.access_token) {
                throw new Error("Token login tidak ditemukan.");
            }

            localStorage.setItem("access_token", result.access_token);

            if (result.user) {
                localStorage.setItem(
                    "studyspot_user",
                    JSON.stringify(result.user)
                );
            }

            showMessage("Login berhasil!", "success");

            setTimeout(() => {
                window.location.href =
                    result.user?.role === "admin"
                        ? "admin-dashboard.html"
                        : "dashboard.html";
            }, 700);

        } catch (error) {
            showMessage(error.message);
        } finally {
            setLoading(button, false, "Masuk");
        }
    });
}

// REGISTER
if (registerForm) {
    registerForm.addEventListener("submit", async (event) => {
        event.preventDefault();

        const button = document.getElementById("registerButton");

        const name = document.getElementById("name").value.trim();
        const email = document.getElementById("email").value.trim();
        const password = document.getElementById("password").value;

        if (password.length < 8) {
            showMessage("Password minimal 8 karakter.");
            return;
        }

        setLoading(button, true, "Daftar Sekarang");

        try {
            await apiRequest("/register", {
                method: "POST",
                body: JSON.stringify({
                    name,
                    email,
                    password
                })
            });

            showMessage(
                "Pendaftaran berhasil! Silakan login.",
                "success"
            );

            registerForm.reset();

            setTimeout(() => {
                window.location.href = "login.html";
            }, 1200);

        } catch (error) {
            showMessage(error.message);
        } finally {
            setLoading(button, false, "Daftar Sekarang");
        }
    });
}
