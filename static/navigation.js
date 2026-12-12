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
})();
