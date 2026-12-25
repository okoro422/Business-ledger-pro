(function () {
  const meta = document.querySelector('meta[name="csrf-token"]');
  const token = meta ? meta.content : "";
  if (!token) return;

  const originalFetch = window.fetch.bind(window);
  window.fetch = function (input, init) {
    init = init ? { ...init } : {};
    const request = input instanceof Request ? input : null;
    const method = (init.method || (request && request.method) || "GET").toUpperCase();
    if (["POST", "PUT", "PATCH", "DELETE"].includes(method)) {
      const headers = new Headers(init.headers || (request && request.headers) || {});
      headers.set("X-CSRF-Token", token);
      init.headers = headers;
    }
    return originalFetch(input, init);
  };
})();
