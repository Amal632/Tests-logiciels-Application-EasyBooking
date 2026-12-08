const login = document.querySelector("#login");
const register = document.querySelector("#register");
const account = document.querySelector("#account");
const title = document.querySelector("#title");
const feedback = document.querySelector("#feedback");
const logout = document.querySelector("#logout");

function message(text = "", error = false) {
  feedback.textContent = text;
  feedback.classList.toggle("error", error);
}

function show(panel, heading, moveFocus = true) {
  for (const section of [login, register, account]) {
    section.hidden = section !== panel;
  }
  title.textContent = heading;
  document.body.classList.toggle("signed-in", panel === account);
  message();
  if (moveFocus) title.focus();
}

function showAccount(profile, moveFocus = true) {
  document.querySelector("#account-email").textContent = profile.email;
  show(account, `Bonjour, ${profile.username}`, moveFocus);
  account.dispatchEvent(new Event("session-started"));
}

async function request(path, method = "GET", data) {
  const options = { method, credentials: "same-origin", cache: "no-store" };
  if (data) {
    options.headers = { "Content-Type": "application/json" };
    options.body = JSON.stringify(data);
  }
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error("Impossible de joindre le serveur. Réessaie dans un instant.");
  }
  if (response.status === 204) return;
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = body?.detail;
    const fallback = response.status === 422
      ? "Vérifie les informations saisies."
      : "La demande a échoué. Réessaie dans un instant.";
    const error = new Error(typeof detail === "string" ? detail : fallback);
    error.status = response.status;
    throw error;
  }
  return body;
}

async function run(button, action) {
  const controls = button.form ? [...button.form.querySelectorAll("button")] : [button];
  controls.forEach((control) => { control.disabled = true; });
  message();
  try {
    await action();
  } catch (error) {
    message(error.message, true);
  } finally {
    controls.forEach((control) => { control.disabled = false; });
  }
}

document.querySelector("#show-register").addEventListener("click", () => {
  login.reset();
  show(register, "Créer un compte");
});
document.querySelector("#show-login").addEventListener("click", () => {
  register.reset();
  show(login, "Connexion");
});

register.addEventListener("submit", (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(register));
  run(event.currentTarget.querySelector("[type=submit]"), async () => {
    const profile = await request("/register", "POST", data);
    register.reset();
    show(login, "Connexion");
    document.querySelector("#login-email").value = profile.email;
    message("Ton compte a été créé. Tu peux te connecter.");
  });
});

login.addEventListener("submit", (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(login));
  run(event.currentTarget.querySelector("[type=submit]"), async () => {
    const profile = await request("/login", "POST", data);
    login.reset();
    showAccount(profile);
  });
});

logout.addEventListener("click", () => {
  run(logout, async () => {
    await request("/logout", "POST");
    account.dispatchEvent(new Event("session-ended"));
    show(login, "Connexion");
    message("Tu es déconnecté.");
  });
});

async function restoreSession() {
  const controls = login.querySelectorAll("button");
  controls.forEach((button) => { button.disabled = true; });
  try {
    showAccount(await request("/me"), false);
  } catch (error) {
    if (error.status !== 401) message(error.message, true);
  } finally {
    controls.forEach((button) => { button.disabled = false; });
  }
}

document.addEventListener("DOMContentLoaded", restoreSession, { once: true });
