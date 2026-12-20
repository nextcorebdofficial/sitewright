"use strict";
// With the server: real stock and signed test payments. On a static host: demo mode, nothing is sent.
const $ = (s) => document.querySelector(s);
const money = (cents) => "$" + (cents / 100).toFixed(2);
const basket = new Map();
let products = [];
const hosted = document.querySelector('meta[name="static-demo"]'); // set when there is no server
let demo = false;
let pending = null;

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

async function load() {
  try {
    let res = hosted ? null : await fetch("api/products").catch(() => null);
    if (!res || !res.ok) {
      demo = true;
      res = await fetch("products.json");
      if (!res.ok) throw new Error(res.status);
    }
    products = await res.json();
    $("#products").replaceChildren(...products.map(card));
    $("#shop-status").textContent = "";
  } catch {
    $("#shop-status").textContent = "The shop could not be loaded. Please reload the page.";
  }
}

function card(p) {
  const add = el("button", { className: "button", type: "button", textContent: p.stock ? "Add" : "Sold out", disabled: !p.stock });
  add.setAttribute("aria-label", "Add " + p.name + " to basket");
  add.dataset.add = p.id;
  add.addEventListener("click", () => {
    change(p.id, 1);
    $("#added").textContent = p.name + ": " + basket.get(p.id) + " in your basket.";
  });
  return el("li", {},
    el("img", { src: p.image, alt: p.name, loading: "lazy", width: 640, height: 480 }),
    el("div", {},
      el("h3", { textContent: p.name }),
      el("p", { textContent: p.description }),
      el("small", { textContent: p.stock > 4 ? "In stock" : p.stock ? "Only " + p.stock + " left" : "Next batch soon" }),
      el("span", { className: "row" }, el("strong", { textContent: money(p.price_cents) }), add)));
}

const stockOf = (id) => products.find((p) => p.id === id).stock;

function change(id, delta) {
  const qty = Math.min(10, stockOf(id), (basket.get(id) || 0) + delta);
  if (qty <= 0) basket.delete(id);
  else basket.set(id, qty);
  draw();
}

function totals() {
  let subtotal = 0;
  for (const [id, qty] of basket) subtotal += products.find((p) => p.id === id).price_cents * qty;
  const shipping = !subtotal || subtotal >= 8000 ? 0 : 700;
  return { shipping, total: subtotal + shipping };
}

function draw() {
  const rows = [...basket].map(([id, qty]) => {
    const p = products.find((x) => x.id === id);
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
  // On a phone the basket is far below the list, so the button and the menu answer too.
  for (const b of document.querySelectorAll("[data-add]")) {
    const p = products.find((x) => String(x.id) === b.dataset.add), qty = basket.get(p.id);
    if (b.disabled) continue;
    b.textContent = qty ? "Added " + qty : "Add";
    b.setAttribute("aria-label", qty ? "Added " + qty + ", add another " + p.name : "Add " + p.name + " to your basket");
  }
  const count = [...basket.values()].reduce((a, b) => a + b, 0);
  $("#count").textContent = count ? " (" + count + ")" : "";
  const t = totals();
  $("#shipping").textContent = money(t.shipping);
  $("#total").textContent = money(t.total);
}

const form = $("#checkout");
function say(text, ok = false) {
  $("#message").textContent = text;
  $("#message").classList.toggle("ok", ok);
}

async function post(path, data) {
  const res = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof body.detail === "string" ? body.detail : "Please check the form and try again.");
  return body;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(form));
  data.items = [...basket].map(([id, qty]) => ({ id, qty }));
  if (!data.items.length) return say("Add something to your basket first.");
  if (data.name.trim().length < 2) return say("Enter your name.");
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(data.email.trim())) return say("Enter a valid email address.");
  if (data.address.trim().length < 10) return say("Enter the full delivery address.");
  const button = form.querySelector("[type=submit]");
  button.disabled = true;
  try {
    pending = demo ? { code: "DEMO", total_cents: totals().total } : await post("api/checkout", data);
    say("");
    form.hidden = true;
    $("#pay").hidden = false;
    $("#pay-text").textContent = `Order ${pending.code}: ${money(pending.total_cents)}.`;
    $("#pay button").focus();
  } catch (e) {
    say(e.message);
  } finally {
    button.disabled = false;
  }
});

$("#pay").addEventListener("click", async (event) => {
  const outcome = event.target.dataset.outcome;
  if (!outcome || !pending) return;
  const buttons = $("#pay").querySelectorAll("button");
  buttons.forEach((b) => (b.disabled = true));
  try {
    const status = demo ? (outcome === "paid" ? "paid" : "cancelled")
      : (await post("api/payments/test", { order: pending.code, token: pending.token, outcome })).status;
    $("#pay").hidden = true;
    form.hidden = false;
    if (status === "paid") {
      basket.clear();
      form.reset();
      say(demo ? "Demo mode: test payment accepted. Nothing was sent." : `Test payment accepted. Order ${pending.code} is paid.`, true);
    } else {
      say("Payment declined. Your basket is still here.");
    }
    pending = null;
    if (!demo) await load();
    draw();
  } catch (e) {
    say(e.message);
    form.hidden = false;
    $("#pay").hidden = true;
  } finally {
    buttons.forEach((b) => (b.disabled = false));
  }
});

load();
