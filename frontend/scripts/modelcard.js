/**
 * Model card module: renders the measured robustness experiments that back the
 * two predictors (crop noise sweep, maize domain-shift matrix, confusion
 * matrix, dataset provenance and limitations).
 */

import { state } from "./state.js";
import { api, ApiError } from "./api.js";
import { esc, heatCell, icon, kvGrid, pct, pick, qs, skeletonBlock, t, toast } from "./ui.js";

const MODEL_LABELS = {
  clean_baseline: "model.baseline",
  noise_robust: "model.robust",
  noise_robust_agrived: "model.proposed",
  agrived_proposed: "model.proposed",
};

const CONDITION_LABELS = {
  clean: "Clean",
  sensor_noise_low: "Noise σ0.03",
  sensor_noise_high: "Noise σ0.06",
  field_shift: "Field shift",
};

function headlineTiles(metrics, lang) {
  const cropHeadline = metrics.crop_recommendation?.models?.noise_robust_agrived?.clean?.accuracy;
  const cropNoisy =
    metrics.crop_recommendation?.models?.noise_robust_agrived?.noisy?.["0.20"]?.accuracy;
  const baselineNoisy =
    metrics.crop_recommendation?.models?.clean_baseline?.noisy?.["0.20"]?.accuracy;
  const diseaseHeadline = metrics.maize_disease?.headline ?? {};

  return kvGrid([
    {
      label: t(lang, "model.cleanAcc") + " · crop",
      value: pct(cropHeadline),
      hint: `σ0.20 → ${pct(cropNoisy)}`,
    },
    {
      label: `${t(lang, "model.baseline")} · σ0.20`,
      value: pct(baselineNoisy),
      hint: "crop",
    },
    {
      label: t(lang, "model.fieldShift"),
      value: pct(diseaseHeadline.field_shift_accuracy?.agrived_proposed_normalised),
      hint: t(lang, "model.proposed"),
    },
    {
      label: `${t(lang, "model.baseline")} · field`,
      value: pct(diseaseHeadline.field_shift_accuracy?.clean_baseline_raw),
      hint: "maize",
    },
  ]);
}

function cropTable(metrics, lang) {
  const models = metrics.crop_recommendation?.models ?? {};
  const baseline = models.clean_baseline ?? {};
  const proposed = models.noise_robust_agrived ?? {};
  const levels = Object.keys(proposed.noisy ?? baseline.noisy ?? {});
  if (!levels.length) return "";

  const rows = levels
    .map((sigma) => {
      const base = baseline.noisy?.[sigma]?.accuracy;
      const prop = proposed.noisy?.[sigma]?.accuracy;
      const best = prop != null && base != null && prop >= base;
      return `
        <tr>
          <td>σ = ${esc(sigma)}</td>
          <td>${heatCell(base)}</td>
          <td class="${best ? "is-best" : ""}">${heatCell(prop, { best })}</td>
          <td class="mono">${base != null && prop != null ? `${((prop - base) * 100).toFixed(1)} pt` : "—"}</td>
        </tr>
      `;
    })
    .join("");

  return `
    <div class="card">
      <div class="card__head card__head--tight">
        <div>
          <h3 class="card__title">${icon("chart")}${esc(t(lang, "model.cropTable"))}</h3>
          <p class="card__subtitle">${esc(t(lang, "model.cropTableNote"))}</p>
        </div>
        <span class="badge">${esc(t(lang, "common.accuracy"))}</span>
      </div>
      <div class="table-wrap">
        <table class="table">
          <thead>
            <tr>
              <th>σ</th>
              <th>${esc(t(lang, "model.baseline"))}</th>
              <th>${esc(t(lang, "model.proposed"))}</th>
              <th>Δ</th>
            </tr>
          </thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
      <p class="small muted" style="margin-top:0.6rem">
        Clean data: ${esc(t(lang, "model.baseline"))} ${pct(
          baseline.clean?.accuracy
        )} · ${esc(t(lang, "model.proposed"))} ${pct(proposed.clean?.accuracy)}
      </p>
    </div>
  `;
}

function diseaseTable(metrics, lang) {
  const models = metrics.maize_disease?.models ?? {};
  const variants =
    metrics.maize_disease?.protocol?.eval_variants ?? Object.keys(models.clean_baseline ?? {});
  if (!variants.length) return "";

  const modes = ["raw", "normalised"];
  const rows = Object.entries(models)
    .map(([modelKey, table]) => {
      const cells = variants
        .map((variant) => {
          const values = modes.map((mode) => table?.[variant]?.[mode]?.accuracy ?? null);
          const best = Math.max(...values.filter((v) => v != null));
          return values
            .map(
              (value) => `<td class="${value === best ? "is-best" : ""}">${heatCell(value)}</td>`
            )
            .join("");
        })
        .join("");
      return `<tr><td>${esc(t(lang, MODEL_LABELS[modelKey] ?? "common.model"))}</td>${cells}</tr>`;
    })
    .join("");

  const head = variants
    .map((variant) => `<th colspan="2">${esc(CONDITION_LABELS[variant] ?? variant)}</th>`)
    .join("");
  const subHead = variants.map(() => `<th>raw</th><th>norm.</th>`).join("");

  return `
    <div class="card">
      <div class="card__head card__head--tight">
        <div>
          <h3 class="card__title">${icon("globe")}${esc(t(lang, "model.diseaseTable"))}</h3>
          <p class="card__subtitle">${esc(t(lang, "model.diseaseTableNote"))}</p>
        </div>
      </div>
      <div class="table-wrap">
        <table class="table">
          <thead>
            <tr><th rowspan="2">${esc(t(lang, "common.model"))}</th>${head}</tr>
            <tr>${subHead}</tr>
          </thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
    </div>
  `;
}

function confusionCard(metrics, lang) {
  const confusion = metrics.maize_disease?.confusion_matrix;
  if (!confusion?.labels?.length) return "";
  const labels = confusion.labels;

  const rows = confusion.matrix
    .map((row, rowIndex) => {
      const total = row.reduce((sum, value) => sum + value, 0) || 1;
      const cells = row
        .map((value, colIndex) => {
          const ratio = value / total;
          const isDiagonal = rowIndex === colIndex;
          return `<td class="${isDiagonal ? "is-best" : ""}">${heatCell(ratio, { best: isDiagonal })}</td>`;
        })
        .join("");
      const names = state.diseases?.find((entry) => entry.key === labels[rowIndex])?.names;
      const display = names ? pick(names, lang) : labels[rowIndex].replace(/_/g, " ");
      return `<tr><td>${esc(display)}</td>${cells}</tr>`;
    })
    .join("");

  return `
    <div class="card">
      <div class="card__head card__head--tight">
        <h3 class="card__title">${icon("chart")}${esc(t(lang, "model.confusion"))}</h3>
      </div>
      <div class="table-wrap">
        <table class="table table--matrix">
          <thead>
            <tr>
              <th>true ↓ / pred →</th>
              ${labels.map((label) => `<th>${esc(label.replace(/_/g, " "))}</th>`).join("")}
            </tr>
          </thead>
          <tbody>${rows}</tbody>
        </table>
      </div>
    </div>
  `;
}

function provenanceCard(metrics, lang) {
  const crop = metrics.crop_recommendation?.dataset ?? {};
  const disease = metrics.maize_disease?.dataset ?? {};
  const protocol = metrics.maize_disease?.protocol ?? {};

  return `
    <div class="card">
      <div class="card__head card__head--tight">
        <h3 class="card__title">${icon("doc")}${esc(t(lang, "model.dataset"))}</h3>
      </div>
      ${kvGrid([
        {
          label: "Crop dataset",
          value: `${crop.samples ?? "—"} ${t(lang, "model.samples")}`,
          hint: `${crop.classes ?? "—"} ${t(lang, "model.classes")}`,
        },
        {
          label: "Maize dataset",
          value: `${disease.samples ?? "—"} ${t(lang, "model.samples")}`,
          hint: `${Object.keys(disease.per_class ?? {}).length} ${t(lang, "model.classes")}`,
        },
        {
          label: "Descriptor",
          value: `${protocol.descriptor_dim ?? "—"}-d`,
          hint: protocol.feature_version ?? "",
        },
        {
          label: t(lang, "model.protocol"),
          value: `${protocol.preprocessing_modes?.length ?? 2} modes`,
          hint: `${protocol.eval_variants?.length ?? 4} conditions`,
        },
      ])}
    </div>
  `;
}

function limitationsCard(metrics, lang) {
  const items = metrics.limitations ?? [];
  if (!items.length) return "";
  return `
    <div class="card">
      <div class="card__head card__head--tight">
        <h3 class="card__title">${icon("warning")}${esc(t(lang, "model.limitations"))}</h3>
      </div>
      <div class="prose small">
        <ul>${items.map((item) => `<li>${esc(pick(item, lang))}</li>`).join("")}</ul>
      </div>
    </div>
  `;
}

/** Render the whole model-card panel. */
export async function renderModelCard({ force = false } = {}) {
  const root = qs("#model-card-content");
  if (!root) return;

  if (state.modelCard && !force) {
    paint(root, state.modelCard, state.lang);
    return;
  }

  root.innerHTML = skeletonBlock(4);
  try {
    const metrics = await api.modelCard();
    state.modelCard = metrics;
    state.modelCardLoaded = true;
    paint(root, metrics, state.lang);
  } catch (error) {
    root.innerHTML = `<div class="card"><p class="small">${
      error instanceof ApiError ? esc(error.message) : esc(String(error))
    }</p></div>`;
    toast(error instanceof ApiError ? error.message : String(error), { type: "error" });
  }
}

function paint(root, metrics, lang) {
  root.innerHTML = `
    <div class="stack">
      <div class="card">
        <div class="card__head card__head--tight">
          <h3 class="card__title">${icon("spark")}${esc(t(lang, "model.headline"))}</h3>
          <span class="badge badge--sky">schema ${esc(metrics.schema_version ?? "1.0.0")}</span>
        </div>
        ${headlineTiles(metrics, lang)}
      </div>
      ${cropTable(metrics, lang)}
      ${diseaseTable(metrics, lang)}
      <div class="split-2">${confusionCard(metrics, lang)}${provenanceCard(metrics, lang)}</div>
      ${limitationsCard(metrics, lang)}
    </div>
  `;
}

/** Re-paint the model card after a language switch. */
export function relabelModelCard() {
  const root = qs("#model-card-content");
  if (root && state.modelCard) paint(root, state.modelCard, state.lang);
}
