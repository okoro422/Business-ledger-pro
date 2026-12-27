(() => {
  const shell = document.querySelector(".app-shell");
  const menuToggle = document.querySelector(".mobile-menu-toggle");
  const backdrop = document.querySelector(".sidebar-backdrop");

  if (!shell || !menuToggle || !backdrop) {
    return;
  }

  const mobileViewport = window.matchMedia("(max-width: 768px)");

  const setNavigationOpen = (isOpen) => {
    shell.classList.toggle("nav-open", isOpen);
    menuToggle.setAttribute("aria-expanded", String(isOpen));
    menuToggle.setAttribute("aria-label", isOpen ? "Close navigation" : "Open navigation");
    document.body.style.overflow = isOpen ? "hidden" : "";
  };

  menuToggle.addEventListener("click", () => {
    setNavigationOpen(!shell.classList.contains("nav-open"));
  });
  backdrop.addEventListener("click", () => setNavigationOpen(false));
  shell.querySelectorAll(".sidebar-link").forEach((link) => {
    link.addEventListener("click", () => setNavigationOpen(false));
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && shell.classList.contains("nav-open")) {
      setNavigationOpen(false);
      menuToggle.focus();
    }
  });
  mobileViewport.addEventListener("change", (event) => {
    if (!event.matches) {
      setNavigationOpen(false);
    }
  });

  const asideBottom = shell.querySelector(".aside-bottom");
  if (asideBottom && !asideBottom.querySelector(".logout-form")) {
    const csrfMeta = document.querySelector('meta[name="csrf-token"]');
    const csrfElement = document.querySelector("[data-csrf-token]");
    const csrfToken =
      (csrfMeta && csrfMeta.content) ||
      (csrfElement && csrfElement.dataset.csrfToken) ||
      document.body.dataset.csrfToken ||
      document.documentElement.dataset.csrfToken ||
      "";
    const form = document.createElement("form");
    form.className = "logout-form";
    form.method = "post";
    form.action = "/logout";
    const csrfInput = document.createElement("input");
    csrfInput.type = "hidden";
    csrfInput.name = "_csrf_token";
    csrfInput.value = csrfToken;
    form.appendChild(csrfInput);
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      let token = "";
      try {
        if (window.bizledgerCsrf && typeof window.bizledgerCsrf.ensureToken === "function") {
          token = await window.bizledgerCsrf.ensureToken(true);
        } else {
          const response = await fetch("/api/csrf", { credentials: "same-origin", cache: "no-store" });
          if (response.ok) {
            const data = await response.json();
            token = data && data.csrf_token ? String(data.csrf_token).trim() : "";
          }
        }
      } catch (_) {
        token = csrfInput.value;
      }
      if (!token) {
        token = csrfInput.value;
      }
      if (token) {
        csrfInput.value = token;
        form.submit();
      }
    });
    const button = document.createElement("button");
    button.type = "submit";
    button.className = "btn btn-secondary btn-compact";
    button.textContent = "Sign out";
    form.appendChild(button);
    asideBottom.appendChild(form);
  }
})();
