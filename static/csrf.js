(function () {
  function getTokenFromMeta() {
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? (meta.content || "").trim() : "";
  }

  let cachedToken = getTokenFromMeta();
  let inflightTokenPromise = null;

  async function ensureToken(forceRefresh = false) {
    if (!forceRefresh && cachedToken) {
      return cachedToken;
    }
    const metaToken = getTokenFromMeta();
    if (!forceRefresh && metaToken) {
      cachedToken = metaToken;
      return cachedToken;
    }
    if (inflightTokenPromise) {
      return inflightTokenPromise;
    }
    inflightTokenPromise = (async () => {
      try {
        const res = await fetch("/api/csrf", {
          credentials: "same-origin",
          cache: "no-store",
        });
        if (res.ok) {
          const data = await res.json();
          if (data && data.csrf_token) {
            cachedToken = String(data.csrf_token).trim();
            const meta = document.querySelector('meta[name="csrf-token"]');
            if (meta) meta.setAttribute("content", cachedToken);
            return cachedToken;
          }
        }
      } catch (_) {
        // Ignore network errors and fall back to whatever token exists.
      } finally {
        inflightTokenPromise = null;
      }
      return cachedToken;
    })();
    return inflightTokenPromise;
  }

  // Expose helper for forms/scripts that need to sync _csrf_token before submitting.
  window.bizledgerCsrf = {
    getToken: () => cachedToken || getTokenFromMeta(),
    ensureToken,
  };

  // Pre-populate if missing from <meta> on pages that rely on dynamic navigation.
  if (!cachedToken) {
    ensureToken(false);
  }

  const originalFetch = window.fetch.bind(window);
  window.fetch = async function (input, init) {
    const nextInit = init ? { ...init } : {};
    const request = input instanceof Request ? input : null;
    const method = (nextInit.method || (request && request.method) || "GET").toUpperCase();
    const url = typeof input === "string" ? input : (request && request.url) || "";
    const isCsrfEndpoint = url.includes("/api/csrf");

    if (!isCsrfEndpoint && ["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
      const token = await ensureToken(false);
      if (token) {
        const headers = new Headers(nextInit.headers || (request && request.headers) || {});
        if (!headers.has("X-CSRF-Token")) {
          headers.set("X-CSRF-Token", token);
        }
        nextInit.headers = headers;
      }
    }

    return originalFetch(input, nextInit);
  };
})();