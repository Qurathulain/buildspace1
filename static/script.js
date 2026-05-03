// BuildSpace – shared interactions

document.addEventListener("DOMContentLoaded", () => {
  setActiveNav();
  setupAuthTabs();
  setupAuthValidation();
  setupLikeButtons();

  const yearNode = document.getElementById("currentYear");
  if (yearNode) yearNode.textContent = String(new Date().getFullYear());
});

// Active nav highlight
function setActiveNav() {
  const current = window.location.pathname;
  document.querySelectorAll(".nav-link").forEach((link) => {
    if (link.getAttribute("href") === current) link.classList.add("active");
  });
}

// Login / Signup tabs
function setupAuthTabs() {
  const loginTab      = document.getElementById("showLogin");
  const signupTab     = document.getElementById("showSignup");
  const loginFormWrap = document.getElementById("loginFormWrap");
  const signupFormWrap= document.getElementById("signupFormWrap");

  if (!loginTab || !signupTab) return;

  const activate = (mode) => {
    const isLogin = mode === "login";
    loginFormWrap.classList.toggle("d-none", !isLogin);
    signupFormWrap.classList.toggle("d-none", isLogin);
    loginTab.classList.toggle("btn-accent",   isLogin);
    loginTab.classList.toggle("btn-outline-light", !isLogin);
    signupTab.classList.toggle("btn-accent",  !isLogin);
    signupTab.classList.toggle("btn-outline-light", isLogin);
  };

  loginTab.addEventListener("click",  () => activate("login"));
  signupTab.addEventListener("click", () => activate("signup"));

  // Auto-open signup tab if URL param present
  if (window.location.search.includes("tab=signup")) activate("signup");
}

// Auth validation
function setupAuthValidation() {
  document.querySelectorAll("#loginForm, #signupForm").forEach((form) => {
    form.addEventListener("submit", (e) => {
      clearFormErrors(form);
      const email    = form.querySelector("input[type='email']");
      const password = form.querySelector("input[type='password']");
      let valid = true;

      if (!email || !/^\S+@\S+\.\S+$/.test(email.value.trim())) {
        showError(form, "Enter a valid email address.");
        valid = false;
      }
      if (!password || password.value.length < 6) {
        showError(form, "Password must be at least 6 characters.");
        valid = false;
      }
      if (!valid) e.preventDefault();
    });
  });
}

function clearFormErrors(form) {
  form.querySelectorAll(".form-note").forEach((n) => n.remove());
}
function showError(form, msg) {
  const note = document.createElement("p");
  note.className = "form-note mt-2";
  note.textContent = msg;
  form.appendChild(note);
}

// Like buttons
function setupLikeButtons() {
  document.addEventListener("click", (e) => {
    const btn = e.target.closest(".like-btn");
    if (!btn) return;
    const liked = btn.classList.toggle("active");
    const match = btn.textContent.match(/\d+/);
    const count = match ? parseInt(match[0]) : 0;
    btn.innerHTML = `${liked ? "♥" : "♡"} ${liked ? count + 1 : Math.max(count - 1, 0)}`;
  });
}
