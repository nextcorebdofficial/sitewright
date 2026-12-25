"use strict";
// Works with the FastAPI server. On a static host (no API) it switches to demo mode and sends nothing.
const $ = (s) => document.querySelector(s);
const money = (cents) => "$" + (cents / 100).toFixed(2);
const basket = new Map();
let products = [];
const hosted = document.querySelector('meta[name="static-demo"]'); // set when there is no server
let demo = false;

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

async function loadProducts() {
  try {
    let res = hosted ? null : await fetch("api/products").catch(() => null);
    if (!res || !res.ok) {
      demo = true;
      res = await fetch("products.json");
      if (!res.ok) throw new Error(res.status);
    }
    products = await res.json();
    $("#products").replaceChildren(...products.map(card));
    $("#menu-status").textContent = "";
  } catch {
    $("#menu-status").textContent = "The menu could not be loaded. Please reload the page.";
  }
}

function card(p) {
  const add = el("button", { className: "button", type: "button", textContent: "Add" });
  add.setAttribute("aria-label", "Add " + p.name + " to your order");
  add.dataset.add = p.id;
  add.addEventListener("click", () => {
    change(p.id, 1);
    $("#added").textContent = p.name + ": " + basket.get(p.id) + " in your order.";
  });
  return el("li", {},
    el("img", { src: p.image, alt: p.name, loading: "lazy", width: 640, height: 480 }),
    el("div", {},
      el("h3", { textContent: p.name }),
      el("p", { textContent: p.description }),
      el("span", { className: "row" }, el("strong", { textContent: money(p.price_cents) }), add)));
}

function change(id, delta) {
  const qty = Math.min(20, (basket.get(id) || 0) + delta);
  if (qty <= 0) basket.delete(id);
  else basket.set(id, qty);
  draw();
}

function draw() {
  let total = 0;
  const rows = [...basket].map(([id, qty]) => {
    const p = products.find((x) => x.id === id);
    total += p.price_cents * qty;
    const step = (text, label, delta) => {
      const b = el("button", { className: "step", type: "button", textContent: text });
      b.setAttribute("aria-label", label + " " + p.name);
      b.dataset.key = id + delta;
      b.addEventListener("click", () => change(id, delta));
      return b;
    };
    return el("li", {}, el("span", { textContent: p.name }), step("−", "Remove one", -1),
      el("span", { textContent: qty }), step("+", "Add one", 1));
  });
  const focused = document.activeElement?.dataset?.key;
  $("#basket").replaceChildren(...rows);
  if (focused) document.querySelector(`[data-key="${focused}"]`)?.focus();
  $("#empty").hidden = rows.length > 0;
  // On a phone the order is far below the list, so the button and the menu answer too.
  for (const b of document.querySelectorAll("[data-add]")) {
    const p = products.find((x) => String(x.id) === b.dataset.add), qty = basket.get(p.id);
    if (b.disabled) continue;
    b.textContent = qty ? "Added " + qty : "Add";
    b.setAttribute("aria-label", qty ? "Added " + qty + ", add another " + p.name : "Add " + p.name + " to your order");
  }
  const count = [...basket.values()].reduce((a, b) => a + b, 0);
  $("#count").textContent = count ? " (" + count + ")" : "";
  $("#total").textContent = money(total);
}

const iso = (d) => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
const inDays = (n) => { const d = new Date(); d.setDate(d.getDate() + n); return d; };

function problem(data) {
  if (!data.items.length) return "Add at least one item first.";
  if (data.name.trim().length < 2) return "Enter your name.";
  if (!/^\+?[0-9 ()-]{6,24}$/.test(data.phone.trim()) || data.phone.replace(/\D/g, "").length < 6) return "Enter a phone number we can call.";
  if (!data.pickup_date || data.pickup_date < iso(inDays(1)) || data.pickup_date > iso(inDays(14))) return "Pick a date from tomorrow up to 14 days ahead.";
  if (new Date(data.pickup_date + "T12:00").getDay() === 1) return "We are closed on Mondays.";
  return "";
}

const form = $("#order-form");
const message = $("#form-message");
form.pickup_date.min = iso(inDays(1));
form.pickup_date.max = iso(inDays(14));

function say(text, ok = false) {
  message.textContent = text;
  message.classList.toggle("ok", ok);
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(form));
  data.items = [...basket].map(([id, qty]) => ({ id, qty }));
  const wrong = problem(data);
  if (wrong) return say(wrong);
  const button = form.querySelector("[type=submit]");
  button.disabled = true;
  try {
    if (demo) {
      finish("Demo mode: your order looks good, and nothing was sent.");
    } else {
      const res = await fetch("api/orders", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) return say(typeof body.detail === "string" ? body.detail : "Please check the form and try again.");
      finish(`Order ${body.code} placed. Total ${money(body.total_cents)}, pay when you collect.`);
    }
  } catch {
    say("We could not reach the bakery. Check your connection and try again.");
  } finally {
    button.disabled = false;
  }
});

function finish(text) {
  basket.clear();
  draw();
  form.reset();
  say(text, true);
}

loadProducts();
