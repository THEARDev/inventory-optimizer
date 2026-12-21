const tabLogin = document.getElementById("tabLogin");
const tabRegister = document.getElementById("tabRegister");
const tabSlider = document.getElementById("tabSlider");
const loginForm = document.getElementById("loginForm");
const registerForm = document.getElementById("registerForm");
const formTitle = document.getElementById("formTitle");
const formSub = document.getElementById("formSub");

function activateTab(which) {
    if (which === "login") {
        tabLogin.classList.add("active");
        tabRegister.classList.remove("active");
        tabSlider.classList.remove("right");
        loginForm.classList.remove("hidden");
        registerForm.classList.add("hidden");
        formTitle.textContent = "Welcome back";
        formSub.textContent = "Log in to open your store dashboard";
    } else {
        tabRegister.classList.add("active");
        tabLogin.classList.remove("active");
        tabSlider.classList.add("right");
        registerForm.classList.remove("hidden");
        loginForm.classList.add("hidden");
        formTitle.textContent = "Create your store";
        formSub.textContent = "Dashboard ready in 2 minutes";
    }
}

tabLogin.onclick = () => activateTab("login");
tabRegister.onclick = () => activateTab("register");

// ===== Login Submit (only username + password) =====
loginForm.onsubmit = async (e) => {
    e.preventDefault();
    const err = document.getElementById("loginError");
    err.textContent = "";
    const btn = loginForm.querySelector("button");
    btn.disabled = true;
    btn.textContent = "Logging in...";
    try {
        const res = await fetch("/api/login", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                username: document.getElementById("loginUser").value,
                password: document.getElementById("loginPass").value
            })
        });
        const data = await res.json();
        if (res.ok) {
            window.location.href = "/dashboard";
        } else {
            err.textContent = data.error || "Login failed";
            btn.disabled = false;
            btn.textContent = "Login →";
        }
    } catch {
        err.textContent = "Could not connect to server";
        btn.disabled = false;
        btn.textContent = "Login →";
    }
};

// ===== Register Submit (full details) =====
registerForm.onsubmit = async (e) => {
    e.preventDefault();
    const err = document.getElementById("regError");
    err.textContent = "";
    const btn = registerForm.querySelector("button");

    const name = document.getElementById("regName").value.trim();
    const username = document.getElementById("regUser").value.trim();
    const password = document.getElementById("regPass").value.trim();
    const storeName = document.getElementById("regStoreName").value.trim();
    const email = document.getElementById("regEmail").value.trim();
    const phone = document.getElementById("regPhone").value.trim();
    const businessType = document.getElementById("regBusiness").value;
    const dob = document.getElementById("regDob").value;
    const city = document.getElementById("regCity").value;

    if (!name || !username || !password) {
        err.textContent = "Name, username and password are required";
        return;
    }
    if (!dob) {
        err.textContent = "Please enter your date of birth";
        return;
    }

    btn.disabled = true;
    btn.textContent = "Creating store...";
    try {
        const res = await fetch("/api/register", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                name,
                username,
                password,
                store_name: storeName || `${name}'s Store`,
                email,
                phone,
                business_type: businessType,
                dob,
                city
            })
        });
        const data = await res.json();
        if (res.ok) {
            window.location.href = "/dashboard";
        } else {
            err.textContent = data.error || "Registration failed";
            btn.disabled = false;
            btn.textContent = "Create Store →";
        }
    } catch {
        err.textContent = "Could not connect to server";
        btn.disabled = false;
        btn.textContent = "Create Store →";
    }
};

// ===== Animated counters + accuracy bar =====
function animateCounter(el, target, suffix, duration = 1200) {
    const startTime = performance.now();
    function tick(now) {
        const p = Math.min(1, (now - startTime) / duration);
        const eased = 1 - Math.pow(1 - p, 3);
        const val = Math.round(target * eased);
        el.textContent = val + suffix;
        if (p < 1) requestAnimationFrame(tick);
    }
    requestAnimationFrame(tick);
}

function startPreviewAnimations() {
    document.querySelectorAll(".pb-num").forEach((el, idx) => {
        const target = parseFloat(el.dataset.target);
        const suffix = el.dataset.suffix || "";
        setTimeout(() => animateCounter(el, target, suffix), 400 + idx * 150);
    });
    const fill = document.getElementById("pbFill");
    const val = document.getElementById("pbVal");
    if (fill && val) {
        setTimeout(() => {
            fill.style.width = "94%";
            animateCounter(val, 94, "%", 1400);
        }, 600);
    }
}

window.addEventListener("load", startPreviewAnimations);