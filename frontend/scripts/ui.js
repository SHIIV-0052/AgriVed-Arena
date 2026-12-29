/**
 * Small DOM + presentational helpers shared by every component.
 * Rendering uses template strings; every interpolated value passes through
 * `esc()` so model or user text can never inject markup.
 */

import { pick, pct, num, t } from "./i18n.js";

export { pick, pct, num, t };

/** HTML-escape any interpolated value. */
export function esc(value) {
  if (value === null || value === undefined) return "";
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function qs(selector, root = document) {
  return root.querySelector(selector);
}

export function qsa(selector, root = document) {
  return Array.from(root.querySelectorAll(selector));
}

export function icon(name, className = "") {
  return `<svg class="${className}" aria-hidden="true"><use href="#i-${name}"></use></svg>`;
}

/** Toast notification (auto-dismissing, dismissible). */
export function toast(message, { type = "info", timeout = 6000 } = {}) {
  const stack = qs("#toast-stack");
  if (!stack) return;

  const node = document.createElement("div");
  node.className = `toast${type === "error" ? " toast--error" : type === "success" ? " toast--success" : ""}`;
  node.setAttribute("role", "status");
  node.innerHTML = `
    <span class="toast__icon">${type === "error" ? "!" : type === "success" ? "✓" : "i"}</span>
    <span>${esc(message)}</span>
    <button class="toast__close" type="button" aria-label="Close">✕</button>
  `;

  const remove = () => node.remove();
  node.querySelector(".toast__close").addEventListener("click", remove);
  stack.appendChild(node);
  window.setTimeout(remove, timeout);
}

/** Toggle a button between idle and busy states, preserving its label. */
export function setBusy(button, busy, busyLabel) {
  if (!button) return;

  if (busy) {
    if (!button.dataset.idleHtml) button.dataset.idleHtml = button.innerHTML;
    button.disabled = true;
    button.innerHTML = `<span class="spinner" aria-hidden="true"></span><span>${esc(
      busyLabel ?? "…"
    )}</span>`;
    return;
  }

  button.disabled = false;
  if (button.dataset.idleHtml) {
    button.innerHTML = button.dataset.idleHtml;
    delete button.dataset.idleHtml;
  }
}

/** Standard empty state used before the first prediction. */
export function emptyState({ iconName = "spark", title, body }) {
  return `
    <div class="card">
      <div class="empty">
        <span class="empty__icon">${icon(iconName)}</span>
        <p class="empty__title">${esc(title)}</p>
        <p>${esc(body)}</p>
      </div>
    </div>
  `;
}

/** Horizontal probability bars. */
export function barList(
  items,
  { lang, labelKey = "name", valueKey = "probability", mutate = "green" }
) {
  return `
    <div class="bar-list">
      ${items
        .map((item, index) => {
          const value = Number(item[valueKey] ?? 0);
          const width = Math.max(2, Math.min(100, value * 100));
          const label = item.names ? pick(item.names, lang) : pick(item[labelKey], lang);
          const rank = item.rank ?? index + 1;
          return `
            <div class="bar-row ${index === 0 ? "" : "bar-row--muted"}" data-tone="${mutate}">
              <div>
                <div class="bar-row__top">
                  <span class="bar-row__label">
                    <span class="bar-row__rank">${esc(rank)}</span>${esc(label)}
                  </span>
                  <span class="bar-row__value">${pct(value)}</span>
                </div>
                <div class="bar-row__track">
                  <div class="bar-row__fill" style="width:${width}%"></div>
                </div>
              </div>
              <div></div>
            </div>
          `;
        })
        .join("")}
    </div>
  `;
}

/** Advisory list with severity accent colours. */
export function advisoryList(advisories, lang) {
  if (!advisories?.length) return "";
  return `
    <div class="advisory-list">
      ${advisories
        .map((advisory) => {
          const level = ["warning", "caution", "info"].includes(advisory.level)
            ? advisory.level
            : "info";
          const glyph = level === "warning" ? "!" : level === "caution" ? "⚑" : "i";
          return `
            <div class="advisory advisory--${level}">
              <span class="advisory__icon" aria-hidden="true">${glyph}</span>
              <span>${esc(pick(advisory.message, lang))}</span>
            </div>
          `;
        })
        .join("")}
    </div>
  `;
}

/** Key/value tile grid. */
export function kvGrid(items) {
  return `
    <div class="kv-grid">
      ${items
        .map(
          (item) => `
          <div class="kv">
            <div class="kv__label">${esc(item.label)}</div>
            <div class="kv__value">${esc(item.value)}</div>
            ${item.hint ? `<div class="kv__hint">${esc(item.hint)}</div>` : ""}
          </div>
        `
        )
        .join("")}
    </div>
  `;
}

/** Heat colour for accuracy tables (0 = red, 1 = green). */
export function heatBackground(value, min = 0.4, max = 1) {
  if (value == null || Number.isNaN(value)) return "transparent";
  const clamped = Math.max(0, Math.min(1, (value - min) / (max - min)));
  const hue = 8 + clamped * 130; // red -> green
  return `hsl(${hue} 72% ${88 - clamped * 18}%)`;
}

export function heatCell(value, { best = false } = {}) {
  const label = value == null ? "—" : pct(value);
  return `<span class="heat" style="background:${heatBackground(value)}">${label}</span>`;
}

/** Loading placeholder shown while a fetch is in flight. */
export function skeletonBlock(lines = 3) {
  return `
    <div class="card">
      <div class="stack">
        ${Array.from({ length: lines })
          .map(
            (_, index) =>
              `<div class="skeleton" style="height:${
                index === 0 ? 22 : 12
              }px;width:${index === 0 ? 46 : 70 + ((index * 7) % 30)}%"></div>`
          )
          .join("")}
      </div>
    </div>
  `;
}

/** Join CSS class names, skipping falsy entries. */
export function cx(...names) {
  return names.filter(Boolean).join(" ");
}

/** Clamp helper used by form controls. */
export function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}
