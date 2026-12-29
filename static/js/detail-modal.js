(function () {
  "use strict";

  const layer = document.createElement("div");
  layer.className = "item-modal-layer";
  layer.id = "shared-detail-layer";
  layer.hidden = true;
  layer.innerHTML = `
    <section class="item-modal shared-detail-modal" role="dialog" aria-modal="true" aria-labelledby="shared-detail-title">
      <header class="item-modal__header">
        <div><p class="eyebrow" id="shared-detail-eyebrow">Details</p><h2 id="shared-detail-title">Details</h2></div>
        <button type="button" class="item-modal__dismiss" id="shared-detail-dismiss" aria-label="Close dialog">×</button>
      </header>
      <div class="item-modal__body shared-detail-body" id="shared-detail-body"></div>
      <footer class="item-modal__footer shared-detail-actions">
        <button type="button" class="btn btn-secondary" data-detail-action="copy">Copy</button>
        <button type="button" class="btn btn-secondary" data-detail-action="reprint">Reprint / RawBT</button>
        <button type="button" class="btn btn-primary" data-detail-action="edit">Edit</button>
      </footer>
    </section>`;
  document.body.appendChild(layer);

  let trigger = null;
  let activeData = null;

  function close() {
    layer.hidden = true;
    document.body.classList.remove("item-modal-open");
    if (trigger) trigger.focus();
  }

  function open(source) {
    trigger = source;
    activeData = source.dataset;
    document.getElementById("shared-detail-eyebrow").textContent = source.dataset.detailEyebrow || "Details";
    document.getElementById("shared-detail-title").textContent = source.dataset.detailTitle || "Details";
    const body = source.dataset.detailBody || "";
    const target = document.getElementById("shared-detail-body");
    target.innerHTML = body;
    const reprint = layer.querySelector('[data-detail-action="reprint"]');
    const edit = layer.querySelector('[data-detail-action="edit"]');
    reprint.hidden = source.dataset.detailReprint !== "true";
    edit.hidden = source.dataset.detailEdit !== "true";
    layer.hidden = false;
    document.body.classList.add("item-modal-open");
    document.getElementById("shared-detail-dismiss").focus();
  }

  document.addEventListener("click", function (event) {
    const source = event.target.closest("[data-detail-open]");
    if (source && !event.target.closest("button, a, input, select, textarea")) open(source);
  });
  document.addEventListener("keydown", function (event) {
    if ((event.key === "Enter" || event.key === " ") && event.target.matches("[data-detail-open]")) {
      event.preventDefault();
      open(event.target);
    }
  });
  document.getElementById("shared-detail-dismiss").addEventListener("click", close);
  layer.addEventListener("click", function (event) {
    if (event.target === layer) close();
  });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && !layer.hidden) close();
  });
  layer.querySelector('[data-detail-action="copy"]').addEventListener("click", async function () {
    const text = document.getElementById("shared-detail-title").textContent + "\n" +
      document.getElementById("shared-detail-body").innerText;
    try {
      await navigator.clipboard.writeText(text);
    } catch (_) {
      window.prompt("Copy details", text);
    }
  });
  layer.querySelector('[data-detail-action="reprint"]').addEventListener("click", function () {
    const receiptId = activeData.detailReceiptId;
    const payload = receiptId && document.getElementById("receipt-payload-" + receiptId);
    if (payload && window.PrinterAdapter) {
      window.PrinterAdapter.printReceipt(JSON.parse(payload.textContent), {
        target: document.querySelector('[name="rawbt"], #settings-printing [name="rawbt"]')?.checked ? "rawbt" : "system",
        paper: "80mm"
      });
    }
  });
  layer.querySelector('[data-detail-action="edit"]').addEventListener("click", function () {
    document.dispatchEvent(new CustomEvent("bizledger:detail-edit", { detail: activeData }));
  });
})();
