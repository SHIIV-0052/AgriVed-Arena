/**
 * Crop recommendation module: form controls, presets, noise simulation and
 * result rendering.
 */

import { state, update } from "./state.js";
import { api, ApiError } from "./api.js";
import {
  advisoryList,
  clamp,
  emptyState,
  esc,
  icon,
  kvGrid,
  num,
  pct,
  pick,
  qs,
  setBusy,
  t,
  toast,
} from "./ui.js";

/** Representative soil/climate profiles used by the "start from" buttons. */
const PRESETS = {
  rice: { N: 82, P: 47, K: 40, temperature: 23.6, humidity: 82, ph: 6.4, rainfall: 236 },
  cotton: { N: 118, P: 45, K: 20, temperature: 24, humidity: 79, ph: 7, rainfall: 80 },
  chickpea: { N: 40, P: 68, K: 79, temperature: 18.2, humidity: 16, ph: 7.3, rainfall: 80 },
  maize: { N: 78, P: 48, K: 20, temperature: 22.4, humidity: 65, ph: 6.3, rainfall: 84 },
};

let lastPayload = null;

/* ------------------------------------------------------------------ form */
function stepFor(field) {
  const span = field.max - field.min;
  const raw = span / 400;
  return Math.max(0.1, Math.round(raw * 10) / 10);
}

function fieldRow(field, lang) {
  const step = stepFor(field);
  const value = field.mean ?? (field.min + field.max) / 2;
  return `
    <div class="field">
      <div class="field__top">
        <label class="field__label" for="field-${esc(field.name)}">${esc(pick(field.label, lang))}</label>
        <span class="field__unit">${esc(field.unit ?? "")}</span>
      </div>
      <div class="field__controls">
        <input
          class="field__input"
          type="number"
          id="field-${esc(field.name)}"
          name="${esc(field.name)}"
          value="${esc(Number(value).toFixed(step < 1 ? 1 : 0))}"
          min="${esc(field.min)}"
          max="${esc(field.max)}"
          step="${esc(step)}"
          inputmode="decimal"
        />
        <input
          class="field__slider"
          type="range"
          data-sync="${esc(field.name)}"
          value="${esc(value)}"
          min="${esc(field.min)}"
          max="${esc(field.max)}"
          step="${esc(step)}"
          aria-label="${esc(pick(field.label, lang))}"
        />
      </div>
    </div>
  `;
}

/** Render (or re-render) the seven input rows. */
export function renderCropFields() {
  const root = qs("#crop-fields");
  if (!root) return;
  if (!state.fields.length) {
    root.innerHTML = `<div class="skeleton" style="height:210px"></div>`;
    return;
  }

  root.innerHTML = state.fields.map((field) => fieldRow(field, state.lang)).join("");

  state.fields.forEach((field) => {
    const number = qs(`#field-${field.name}`);
    const slider = root.querySelector(`[data-sync="${field.name}"]`);
    if (!number || !slider) return;

    slider.addEventListener("input", () => {
      number.value = slider.value;
    });
    number.addEventListener("input", () => {
      const parsed = Number(number.value);
      if (Number.isFinite(parsed)) slider.value = String(clamp(parsed, field.min, field.max));
    });
  });
}

function renderPresets() {
  const root = qs("#crop-presets");
  if (!root) return;
  root.innerHTML = Object.keys(PRESETS)
    .map(
      (key) => `
        <button class="btn btn--ghost btn--sm" type="button" data-preset="${key}">
          ${esc(t(state.lang, `crop.preset.${key}`))}
        </button>
      `
    )
    .join("");

  root.querySelectorAll("[data-preset]").forEach((button) => {
    button.addEventListener("click", () => applyPreset(button.dataset.preset));
  });
}

function applyPreset(key) {
  const preset = PRESETS[key];
  if (!preset) return;
  Object.entries(preset).forEach(([name, value]) => {
    const number = qs(`#field-${name}`);
    const slider = qs(`[data-sync="${name}"]`);
    const field = state.fields.find((item) => item.name === name);
    if (!number || !slider) return;
    const step = field ? stepFor(field) : 1;
    number.value = String(value);
    slider.value = String(value);
    number.step = String(step);
  });
  toast(t(state.lang, "crop.presetApplied"), { type: "success", timeout: 3200 });
}

function resetToMeans() {
  state.fields.forEach((field) => {
    const number = qs(`#field-${field.name}`);
    const slider = qs(`[data-sync="${field.name}"]`);
    if (!number || !slider) return;
    const value = field.mean ?? (field.min + field.max) / 2;
    number.value = String(Number(value).toFixed(1));
    slider.value = String(value);
  });
}

function collectValues() {
  const values = {};
  for (const field of state.fields) {
    const input = qs(`#field-${field.name}`);
    const parsed = Number(input?.value);
    if (!Number.isFinite(parsed)) return null;
    if (parsed < field.min || parsed > field.max) return null;
    values[field.name] = parsed;
  }
  return values;
}

/* ---------------------------------------------------------------- submit */
async function submit(event) {
  event?.preventDefault();
  const values = collectValues();
  if (!values) {
    toast(`${t(state.lang, "common.errorTitle")}: ${t(state.lang, "crop.formSubtitle")}`, {
      type: "error",
    });
    return;
  }

  const button = qs("#crop-submit");
  const payload = {
    ...values,
    top_k: 3,
    sensor_noise: state.sensorNoise / 100,
    seed: Math.floor(Math.random() * 2 ** 31),
  };
  lastPayload = payload;

  setBusy(button, true, t(state.lang, "common.loading"));
  update({ cropPending: true });

  try {
    const result = await api.recommendCrop(payload);
    update({ cropResult: result, cropPending: false });
  } catch (error) {
    update({ cropPending: false });
    const message = error instanceof ApiError ? error.message : String(error);
    toast(message, { type: "error" });
  } finally {
    setBusy(button, false);
    const label = button.querySelector("span:last-child");
    if (label) label.textContent = t(state.lang, "crop.submit");
  }
}

/* ---------------------------------------------------------------- render */
function predictionCard(result, lang) {
  const top = result.prediction;
  const confidence = Number(result.diagnostics?.confidence ?? top.probability ?? 0);
  const family = top.family ? pick(top.family.labels, lang) : null;
  const season = top.season ? pick(top.season.labels, lang) : null;
  const noise = Number(result.diagnostics?.sensor_noise ?? 0);

  return `
    <div class="card card--accent">
      <div class="prediction">
        <span class="prediction__kicker">${esc(t(lang, "crop.resultTitle"))}</span>
        <div class="prediction__name">${esc(pick(top.names, lang))}</div>
        <div class="prediction__sci">${esc(top.scientific ?? "")}</div>
        <div class="prediction__chips">
          ${family ? `<span class="chip">${esc(family)}</span>` : ""}
          ${season ? `<span class="chip">${esc(season)}</span>` : ""}
          <span class="chip">${esc(t(lang, "crop.confidence"))}: ${pct(confidence)}</span>
        </div>
        <div class="confidence">
          <div class="confidence__head">
            <span>${esc(t(lang, "crop.confidence"))}</span>
            <span class="confidence__value">${pct(confidence)}</span>
          </div>
          <div class="confidence__track">
            <div class="confidence__fill" style="width:${clamp(confidence * 100, 2, 100)}%"></div>
          </div>
        </div>
        <p class="small" style="color: rgba(234,250,240,0.72); margin-top: 0.85rem">
          ${esc(t(lang, "crop.modelNote"))} ${pct(result.model?.noise_benchmark?.agrived_accuracy)} ·
          ${esc(t(lang, "model.baseline"))} ${pct(result.model?.noise_benchmark?.baseline_accuracy)} ·
          σ = ${num(noise, 2)}
        </p>
      </div>
    </div>
  `;
}

function whyCard(result, lang) {
  const rows = result.explanation ?? [];
  if (!rows.length) return "";

  return `
    <div class="card">
      <div class="card__head card__head--tight">
        <div>
          <h3 class="card__title">${icon("spark")}${esc(t(lang, "crop.why"))}</h3>
          <p class="card__subtitle">${esc(t(lang, "crop.whyHint"))}</p>
        </div>
      </div>
      <div class="explain">
        ${rows
          .map((row) => {
            const position = clamp(50 + Number(row.deviation) * 16, 5, 95);
            const direction = row.deviation >= 0 ? "above" : "below";
            const unit = row.unit ? ` ${row.unit}` : "";
            return `
              <div class="explain-row" title="${esc(
                `${num(row.value)}${unit} vs ${num(row.typical)}${unit}`
              )}">
                <span class="explain-row__label">${esc(pick(row.label, lang))}</span>
                <div class="explain-row__axis">
                  <span class="explain-row__marker ${direction === "above" ? "is-above" : ""}" style="left:${position}%"></span>
                </div>
                <span class="explain-row__value">${num(row.value)}${esc(unit)}</span>
              </div>
            `;
          })
          .join("")}
      </div>
    </div>
  `;
}

function rankingCard(result, lang) {
  return `
    <div class="card">
      <div class="card__head card__head--tight">
        <h3 class="card__title">${icon("chart")}${esc(t(lang, "crop.matches"))}</h3>
      </div>
      ${(result.ranking ?? [])
        .map((candidate, index) => {
          const value = Number(candidate.probability ?? 0);
          return `
            <div class="bar-row ${index === 0 ? "" : "bar-row--muted"}" style="margin-bottom:0.5rem">
              <div>
                <div class="bar-row__top">
                  <span class="bar-row__label">
                    <span class="bar-row__rank">${esc(candidate.rank ?? index + 1)}</span>${esc(
                      pick(candidate.names, lang)
                    )}
                  </span>
                  <span class="bar-row__value">${pct(value)}</span>
                </div>
                <div class="bar-row__track">
                  <div class="bar-row__fill" style="width:${clamp(value * 100, 2, 100)}%"></div>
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

function advisoriesCard(result, lang) {
  const list = result.advisories ?? [];
  return `
    <div class="card">
      <div class="card__head card__head--tight">
        <h3 class="card__title">${icon("leaf")}${esc(t(lang, "crop.advisories"))}</h3>
      </div>
      ${
        list.length
          ? advisoryList(list, lang)
          : `<p class="small muted">${esc(t(lang, "crop.advisoriesEmpty"))}</p>`
      }
    </div>
  `;
}

function diagnosticsCard(result, lang) {
  const diagnostics = result.diagnostics ?? {};
  const model = result.model ?? {};
  const items = [
    {
      label: t(lang, "crop.confidence"),
      value: pct(diagnostics.confidence),
      hint: `${t(lang, "crop.relative")} · ${num(diagnostics.entropy, 2)} nats`,
    },
    {
      label: t(lang, "crop.noiseApplied"),
      value: `σ = ${num(Number(diagnostics.sensor_noise ?? 0) * 100, 0)}%`,
      hint: `${t(lang, "model.accuracy")} ${pct(model.noise_benchmark?.agrived_accuracy)}`,
    },
    {
      label: t(lang, "crop.ood"),
      value: diagnostics.out_of_distribution ? t(lang, "crop.yes") : t(lang, "crop.no"),
      hint: `d = ${num(diagnostics.centroid_distance, 2)} / ${num(diagnostics.ood_threshold, 2)}`,
    },
    {
      label: t(lang, "common.trainSize"),
      value: num(model.train_size, 0),
      hint: `${t(lang, "common.model")} v${esc(model.version ?? "1.0.0")}`,
    },
  ];
  return `
    <div class="card">
      <div class="card__head card__head--tight">
        <h3 class="card__title">${icon("scan")}${esc(t(lang, "crop.diagnostics"))}</h3>
      </div>
      ${kvGrid(items)}
    </div>
  `;
}

function profileCard(result, lang) {
  const profile = result.profile?.features ?? {};
  const features = state.fields.filter((field) => profile[field.name]);
  if (!features.length) return "";

  return `
    <div class="card">
      <div class="card__head card__head--tight">
        <div>
          <h3 class="card__title">${icon("doc")}${esc(t(lang, "crop.profile"))}</h3>
          <p class="card__subtitle">${esc(t(lang, "crop.profileHint"))}</p>
        </div>
      </div>
      ${kvGrid(
        features.map((field) => ({
          label: pick(field.label, lang),
          value: `${num(profile[field.name].mean)} ± ${num(profile[field.name].std)}`,
          hint: field.unit,
        }))
      )}
    </div>
  `;
}

/** Paint the right-hand result column. */
export function renderCropResult() {
  const root = qs("#crop-result");
  if (!root) return;
  const { cropResult, lang } = state;

  if (!cropResult) {
    root.innerHTML = emptyState({
      iconName: "sprout",
      title: t(lang, "crop.emptyTitle"),
      body: t(lang, "crop.emptyBody"),
    });
    return;
  }

  root.innerHTML = `
    ${predictionCard(cropResult, lang)}
    <div class="split-2">${whyCard(cropResult, lang)}${rankingCard(cropResult, lang)}</div>
    ${advisoriesCard(cropResult, lang)}
    <div class="split-2">${diagnosticsCard(cropResult, lang)}${profileCard(cropResult, lang)}</div>
  `;
}

/* ------------------------------------------------------------------- init */
export function initCropModule() {
  renderPresets();
  renderCropFields();
  renderCropResult();

  const form = qs("#crop-form");
  form?.addEventListener("submit", submit);
  form?.addEventListener("reset", (event) => {
    event.preventDefault();
    resetToMeans();
    update({ cropResult: null });
    lastPayload = null;
  });

  const noiseRange = qs("#noise-range");
  const noiseValue = qs("#noise-value");
  noiseRange?.addEventListener("input", () => {
    const value = Number(noiseRange.value);
    update({ sensorNoise: value });
    if (noiseValue) noiseValue.textContent = `${value}%`;
  });

  if (noiseValue) noiseValue.textContent = `${state.sensorNoise}%`;
  if (noiseRange) noiseRange.value = String(state.sensorNoise);
}

/** Re-request the last query, e.g. to compare noise levels quickly. */
export async function replayLastCropQuery() {
  if (!lastPayload) return null;
  return api.recommendCrop({ ...lastPayload, seed: Math.floor(Math.random() * 2 ** 31) });
}
