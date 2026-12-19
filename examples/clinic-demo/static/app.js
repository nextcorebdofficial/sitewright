"use strict";
// With the server: real free times. On a static host: demo mode with sample times, nothing is sent.
const $ = (s) => document.querySelector(s);
const form = $("#booking");
let services = [];
const hosted = document.querySelector('meta[name="static-demo"]'); // set when there is no server
let demo = false;
let chosen = "";

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}

async function api(path, data) {
  const res = await fetch(path, data && { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof body.detail === "string" ? body.detail : "Please check the form and try again.");
  return body;
}

const iso = (d) => new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
const inDays = (n) => { const d = new Date(); d.setDate(d.getDate() + n); return d; };
form.day.min = iso(new Date());
form.day.max = iso(inDays(30));

async function load() {
  try {
    services = await (hosted ? Promise.reject() : api("api/services")).catch(async () => { demo = true; return api("services.json"); });
    $("#service-list").replaceChildren(...services.map((s) => el("li", {}, el("div", {},
      el("h3", { textContent: s.name }), el("p", { textContent: s.description }),
      el("strong", { textContent: `${s.price} · ${s.minutes} min` })))));
    form.service.replaceChildren(...services.map((s) => new Option(s.name, s.id)));
  } catch {
    $("#times-status").textContent = "Booking could not be loaded. Please reload the page.";
  }
}

function sampleTimes(service, day) {
  if (new Date(day + "T12:00").getDay() === 0) throw new Error("We are closed on Sundays.");
  const length = services.find((s) => s.id === service).minutes;
  const list = [];
  for (let m = 540; m + length <= 1020; m += 90) list.push(String(Math.floor(m / 60)).padStart(2, "0") + ":" + String(m % 60).padStart(2, "0"));
  return list;
}

let request = 0;
async function showTimes() {
  const { service, day } = Object.fromEntries(new FormData(form));
  chosen = "";
  $("#times").replaceChildren();
  if (!day) return;
  const mine = ++request;
  $("#times-status").textContent = "Looking for free times…";
  try {
    if (day < form.day.min || day > form.day.max) throw new Error("Pick a date from today up to 30 days ahead.");
    const times = demo ? sampleTimes(service, day) : await api(`api/times?service=${encodeURIComponent(service)}&day=${day}`);
    if (mine !== request) return; // an older answer arrived late
    $("#times").replaceChildren(...times.map((t) => {
      const b = el("button", { type: "button", className: "time", textContent: t });
      b.setAttribute("aria-pressed", "false");
      b.addEventListener("click", () => {
        chosen = t;
        document.querySelectorAll(".time").forEach((x) => x.setAttribute("aria-pressed", String(x === b)));
      });
      return b;
    }));
    $("#times-status").textContent = times.length ? "" : "No free times that day. Try another.";
  } catch (e) {
    if (mine === request) $("#times-status").textContent = e.message;
  }
}

form.service.addEventListener("change", showTimes);
form.day.addEventListener("change", showTimes);

function say(selector, text, ok = false) {
  $(selector).textContent = text;
  $(selector).classList.toggle("ok", ok);
}

const phoneOk = (v) => /^\+?[0-9 ()-]{6,24}$/.test(v.trim()) && v.replace(/\D/g, "").length >= 6;

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = { ...Object.fromEntries(new FormData(form)), time: chosen };
  if (!data.day || !chosen) return say("#message", "Pick a date and a free time first.");
  if (data.name.trim().length < 2) return say("#message", "Enter your name.");
  if (!phoneOk(data.phone)) return say("#message", "Enter a phone number we can call.");
  const button = form.querySelector("[type=submit]");
  button.disabled = true;
  try {
    const made = demo ? null : await api("api/bookings", data);
    form.reset();
    $("#times").replaceChildren();
    chosen = "";
    $("#times-status").textContent = "Pick a date to see the times.";
    say("#message", demo ? "Demo mode: your booking looks good, and nothing was sent."
      : `Booked for ${made.day} at ${made.time}. Your code is ${made.code}; keep it to cancel.`, true);
  } catch (e) {
    say("#message", e.message);
    showTimes();
  } finally {
    button.disabled = false;
  }
});

$("#cancel-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const data = Object.fromEntries(new FormData(event.target));
  if (!data.code.trim() || !phoneOk(data.phone)) return say("#cancel-message", "Enter your booking code and phone number.");
  if (demo) return say("#cancel-message", "Demo mode: there is no booking to cancel.", true);
  try {
    const done = await api("api/bookings/cancel", data);
    event.target.reset();
    say("#cancel-message", `Visit ${done.cancelled} is cancelled.`, true);
    showTimes();
  } catch (e) {
    say("#cancel-message", e.message);
  }
});

load();
