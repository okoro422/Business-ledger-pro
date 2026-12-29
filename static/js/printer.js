(function (root) {
  "use strict";

  const modes = {
    system: "system",
    rawbt: "rawbt",
    share: "share"
  };

  function text(payload) {
    const business = payload.business || {};
    const lines = [
      business.name || "",
      business.representative ? "Representative: " + business.representative : "",
      business.phone ? "Phone: " + business.phone : "",
      business.address || "",
      "",
      "RECEIPT " + (payload.receiptId || ""),
      payload.date || "",
      "Customer: " + (payload.customer || "Walk-in Customer"),
      "Payment: " + (payload.paymentMethod || ""),
      ""
    ];
    (payload.items || []).forEach(function (item) {
      const name = item.name || item.description || "Item";
      const quantity = item.quantity == null ? "" : item.quantity;
      const amount = item.amount != null ? item.amount : item.total;
      lines.push(name);
      if (quantity !== "") lines.push("  " + quantity + " x " + (item.rate != null ? item.rate : "") + " = " + (amount != null ? amount : ""));
    });
    lines.push("");
    if (payload.subtotal != null) lines.push("Subtotal: " + payload.subtotal);
    lines.push("TOTAL: " + (payload.total != null ? payload.total : ""));
    if (payload.paid != null) lines.push("Paid: " + payload.paid);
    if (payload.balance != null) lines.push("Balance: " + payload.balance);
    if (payload.footer) lines.push("", payload.footer);
    return lines.filter(function (line, index) {
      return line !== "" || index === 0 || lines[index - 1] !== "";
    }).join("\n");
  }

  function base64Utf8(value) {
    const bytes = new TextEncoder().encode(value);
    let binary = "";
    bytes.forEach(function (byte) { binary += String.fromCharCode(byte); });
    return root.btoa(binary);
  }

  function nativePrint(payload, options) {
    const bridge = root.PrinterBridge || root.printerBridge;
    if (bridge && typeof bridge.printReceipt === "function") {
      return bridge.printReceipt(payload, options);
    }
    if (root.Capacitor && root.Capacitor.Plugins &&
        root.Capacitor.Plugins.Printer &&
        typeof root.Capacitor.Plugins.Printer.printReceipt === "function") {
      return root.Capacitor.Plugins.Printer.printReceipt(payload, options);
    }
    if (root.electronPrinter && typeof root.electronPrinter.printReceipt === "function") {
      return root.electronPrinter.printReceipt(payload, options);
    }
    return null;
  }

  async function share(payload) {
    const receiptText = text(payload);
    if (root.navigator.share) {
      await root.navigator.share({ title: "Receipt " + (payload.receiptId || ""), text: receiptText });
      return;
    }
    if (root.navigator.clipboard && root.navigator.clipboard.writeText) {
      await root.navigator.clipboard.writeText(receiptText);
      root.alert("Receipt copied to the clipboard.");
      return;
    }
    const textarea = document.createElement("textarea");
    textarea.value = receiptText;
    textarea.style.position = "fixed";
    textarea.style.opacity = "0";
    document.body.appendChild(textarea);
    textarea.select();
    if (!document.execCommand("copy")) throw new Error("Copy is not supported by this browser.");
    textarea.remove();
    root.alert("Receipt copied to the clipboard.");
  }

  function systemPrint(payload, options) {
    document.body.dataset.printPaper = options.paper || "standard";
    const printTarget = options.printTarget ? document.querySelector(options.printTarget) : null;
    if (printTarget) printTarget.hidden = false;
    document.querySelectorAll(".printable-receipt").forEach(function (element) {
      element.classList.toggle("active-print-receipt", element === printTarget);
    });
    if (printTarget) printTarget.classList.add("active-print-receipt");
    root.print();
  }

  function rawbtPrint(payload) {
    root.location.href = "rawbt:base64," + base64Utf8(text(payload));
  }

  async function printReceipt(payload, options) {
    options = options || {};
    const target = options.target || modes.system;
    const nativeResult = target === "native" ? nativePrint(payload, options) : null;
    if (nativeResult !== null) return Promise.resolve(nativeResult);
    if (target === "native") {
      // Native bridge unavailable: use an explicitly configured fallback.
      const fallback = options.fallback || "rawbt";
      return printReceipt(payload, Object.assign({}, options, { target: fallback }));
    }
    if (target === modes.rawbt) {
      rawbtPrint(payload);
      return;
    }
    if (target === modes.share) {
      return share(payload);
    }
    if (target === modes.system) {
      systemPrint(payload, options);
      return;
    }
    throw new Error("Unknown printer target: " + target);
  }

  root.PrinterAdapter = Object.freeze({
    printReceipt: printReceipt,
    modes: modes,
    receiptText: text
  });
})(window);
