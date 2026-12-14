"use strict";
const $ = (s) => document.querySelector(s);
let token = "";

const cell = (...children) => { const td = document.createElement("td"); td.append(...children); return td; };

async function api(path, options = {}) {
  const res = await fetch(path, { ...options, headers: { Authorization: "Bearer " + token, "Content-Type": "application/json" } });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.detail || "Request failed");
  return body;
}

async function show() {
  try {
    const orders = await api("api/admin/orders");
    $("#rows").replaceChildren(...orders.map((o) => {
      const status = document.createElement("select");
      status.setAttribute("aria-label", "Status of " + o.code);
      for (const s of ["new", "baking", "ready", "collected", "cancelled"]) status.add(new Option(s, s, false, s === o.status));
      status.addEventListener("change", () => api("api/admin/orders/" + o.code, { method: "PATCH", body: JSON.stringify({ status: status.value }) })
        .catch((e) => { $("#admin-message").textContent = e.message; }));
      const tr = document.createElement("tr");
      tr.append(cell(o.pickup_date + " " + o.slot), cell(o.code), cell(o.name + ", " + o.phone + (o.note ? " (" + o.note + ")" : "")),
        cell(o.items.map((i) => i.qty + " × " + i.name).join(", ")), cell("$" + (o.total_cents / 100).toFixed(2)), cell(status));
      return tr;
    }));
    $("#admin-message").textContent = orders.length ? "" : "No orders yet.";
  } catch (e) {
    $("#admin-message").textContent = e.message;
  }
}

$("#login").addEventListener("submit", (event) => {
  event.preventDefault();
  token = event.target.token.value;
  show();
});
