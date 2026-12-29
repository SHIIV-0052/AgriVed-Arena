/**
 * Maize leaf disease module: upload/drag-drop, demo samples, pre-processing
 * mode switch, and the diagnosis result view (including the cross-domain
 * comparison between raw and normalised inference).
 */

import { state, update, releaseSelection } from "./state.js";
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
  qsa,
  setBusy,
  t,
  toast,
} from "./ui.js";

const ACCEPTED = ["image/jpeg", "image/jpg", "image/png", "image/webp", "image/bmp"];
const MAX_BYTES = 8 * 1024 * 1024;

/* --------------------------------------------------------------- dropzone */
function dropzoneMarkup(lang) {
  if (state.selection) {
    return `
      <img class="dropzone__preview" src="${esc(state.selection.url)}" alt="${esc(
        t(lang, "disease.uploadTitle")
      )}" />
      <div class="dropzone__overlay">
        <span>${esc(state.selection.name)}</span>
        <button class="btn btn--sm btn--dark" type="button" data-clear-selection>
          ${esc(t(lang, "common.close"))}
        </button>
      </div>
    `;
  }

  return `
    <span class="dropzone__icon">${icon("upload")}</span>
    <span class="dropzone__title">${esc(t(lang, "disease.uploadTitle"))}</span>
    <span class="dropzone__hint">${esc(t(lang, "disease.uploadHint"))}</span>
  `;
}

function renderDropzone() {
  const zone = qs("#leaf-dropzone");
  const input = qs("#leaf-input");
  if (!zone || !input) return;

  zone.classList.toggle("has-image", Boolean(state.selection));
  zone.innerHTML = dropzoneMarkup(state.lang);
  zone.appendChild(input);

  const submitButton = qs("#leaf-submit");
  if (submitButton) submitButton.disabled = !state.selection || state.diseasePending;
}

function setSelection(file, { sampleId } = {}) {
  if (!ACCEPTED.includes(file.type) && !/\.(jpe?g|png|webp|bmp)$/i.test(file.name)) {
    toast("Only JPEG, PNG, WebP or BMP images are supported.", { type: "error" });
    return;
  }
  if (file.size > MAX_BYTES) {
    toast("That image is larger than 8 MB. Please pick a smaller photo.", { type: "error" });
    return;
  }

  releaseSelection();
  update({
    selection: {
      file,
      url: URL.createObjectURL(file),
      name: file.name,
      sampleId,
    },
  });

  qsa(".sample-thumb").forEach((thumb) => {
    thumb.classList.toggle("is-active", thumb.dataset.sample === sampleId);
  });
  renderDropzone();
}

function clearSelection() {
  releaseSelection();
  update({ selection: null });
  qsa(".sample-thumb").forEach((thumb) => thumb.classList.remove("is-active"));
  renderDropzone();
}

/* --------------------------------------------------------------- samples */
export function renderSamples() {
  const root = qs("#leaf-samples");
  if (!root) return;
  if (!state.samples.length) {
    root.innerHTML = `<p class="small muted">—</p>`;
    return;
  }

  root.innerHTML = state.samples
    .map(
      (sample) => `
        <button class="sample-thumb" type="button" data-sample="${esc(sample.id)}" title="${esc(
          pick(sample.names, state.lang)
        )}">
          <img src="${esc(sample.url)}" alt="${esc(pick(sample.names, state.lang))}" loading="lazy" />
          <span class="sample-thumb__tag">${esc(pick(sample.names, state.lang))}</span>
        </button>
      `
    )
    .join("");
}

async function useSample(sampleId) {
  const sample = state.samples.find((item) => item.id === sampleId);
  if (!sample) return;

  try {
    const response = await fetch(sample.url);
    if (!response.ok) throw new Error("sample not available");
    const blob = await response.blob();
    const file = new File([blob], `${sampleId}.jpg`, { type: "image/jpeg" });
    setSelection(file, { sampleId });
    await classify();
  } catch (error) {
    toast(error.message ?? String(error), { type: "error" });
  }
}

/* --------------------------------------------------------------- classify */
async function classify() {
  if (!state.selection || state.diseasePending) return;

  const button = qs("#leaf-submit");
  setBusy(button, true, t(state.lang, "common.loading"));
  update({ diseasePending: true });

  try {
    const result = await api.classifyImage(state.selection.file, state.mode);
    update({ diseaseResult: result, diseasePending: false });
  } catch (error) {
    update({ diseasePending: false });
    toast(error instanceof ApiError ? error.message : String(error), { type: "error" });
  } finally {
    setBusy(button, false);
    const label = button?.querySelector("span:last-child");
    if (label) label.textContent = t(state.lang, "disease.submit");
    const submitButton = qs("#leaf-submit");
    if (submitButton) submitButton.disabled = !state.selection;
  }
}

/* ----------------------------------------------------------------- render */
function diagnosisCard(result, lang) {
  const top = result.prediction;
  const confidence = Number(top.probability ?? 0);
  const modeKey =
    result.cross_domain?.primary_mode === "raw" ? "disease.modeRaw" : "disease.modeNormalised";

  return `
    <div class="card card--accent">
      <div class="prediction">
        <span class="prediction__kicker">${esc(t(lang, "disease.resultTitle"))}</span>
        <div class="prediction__name">${esc(pick(top.names, lang))}</div>
        <div class="prediction__sci">${esc(top.pathogen ?? "")}</div>
        <div class="prediction__chips">
          <span class="chip">${esc(t(lang, modeKey))}</span>
          <span class="chip">${esc(t(lang, "disease.severity"))}: ${esc(
            pick(result.severity?.band_labels, lang)
          )}</span>
        </div>
        <div class="confidence">
          <div class="confidence__head">
            <span>${esc(t(lang, "common.confidence"))}</span>
            <span class="confidence__value">${pct(confidence)}</span>
          </div>
          <div class="confidence__track">
            <div class="confidence__fill" style="width:${clamp(confidence * 100, 2, 100)}%"></div>
          </div>
        </div>
      </div>
    </div>
  `;
}

function classScoreCard(result, lang) {
  return `
    <div class="card">
      <div class="card__head card__head--tight">
        <h3 class="card__title">${icon("chart")}${esc(t(lang, "disease.classScores"))}</h3>
      </div>
      <div class="bar-list">
        ${(result.candidates ?? [])
          .map((candidate, index) => {
            const value = Number(candidate.probability ?? 0);
            return `
              <div class="bar-row ${index === 0 ? "" : "bar-row--muted"}">
                <div>
                  <div class="bar-row__top">
                    <span class="bar-row__label">${esc(pick(candidate.names, lang))}</span>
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
    </div>
  `;
}

function severityCard(result, lang) {
  const severity = result.severity ?? {};
  const score = clamp(Number(severity.score ?? 0), 0, 1);
  return `
    <div class="card">
      <div class="card__head card__head--tight">
        <div>
          <h3 class="card__title">${icon("warning")}${esc(t(lang, "disease.severity"))}</h3>
          <p class="card__subtitle">${esc(t(lang, "disease.severityHint"))}</p>
        </div>
        <span class="badge badge--earth">${esc(pick(severity.band_labels, lang))}</span>
      </div>
      <div class="severity">
        <div class="severity__track">
          <span class="severity__marker" style="left:${clamp(score * 100, 3, 97)}%"></span>
        </div>
        <div class="severity__labels">
          <span>0.00</span>
          <span>${num(score, 2)}</span>
          <span>1.00</span>
        </div>
      </div>
    </div>
  `;
}

function leafStatsCard(result, lang) {
  const stats = result.leaf_statistics ?? {};
  return `
    <div class="card">
      <div class="card__head card__head--tight">
        <h3 class="card__title">${icon("scan")}${esc(t(lang, "disease.leafStats"))}</h3>
      </div>
      ${kvGrid([
        {
          label: t(lang, "disease.leafRatio"),
          value: pct(stats.leaf_ratio, 1),
          hint: t(lang, "disease.hintFoliage"),
        },
        {
          label: t(lang, "disease.lesionRatio"),
          value: pct(stats.lesion_ratio, 1),
          hint: t(lang, "disease.hintNonGreen"),
        },
        {
          label: t(lang, "disease.chlorosis"),
          value: num(stats.chlorosis_index, 2),
          hint: t(lang, "disease.hintGreenness"),
        },
        {
          label: t(lang, "disease.sentiment"),
          value: num(stats.mean_saturation, 2),
          hint: t(lang, "disease.hintSaturation"),
        },
      ])}
    </div>
  `;
}

function crossDomainCard(result, lang) {
  const cross = result.cross_domain ?? {};
  const modes = cross.modes ?? {};
  const benchmark = cross.benchmark ?? {};
  const order = ["normalised", "raw"];

  const modeCard = (mode) => {
    const entry = modes[mode];
    if (!entry) return "";
    const isPrimary = cross.primary_mode === mode;
    return `
      <div class="mode-card ${isPrimary ? "is-primary" : ""}">
        <div class="mode-card__head">
          <span class="mode-card__title">${
            mode === "raw"
              ? esc(t(lang, "disease.modeRaw"))
              : esc(t(lang, "disease.modeNormalised"))
          }</span>
          ${isPrimary ? `<span class="badge badge--sky">★</span>` : ""}
        </div>
        <div class="row-between">
          <span class="small">${esc(pick(entry.predicted_names, lang))}</span>
          <span class="mode-card__value">${pct(entry.confidence)}</span>
        </div>
      </div>
    `;
  };

  const shift = benchmark.field_shift_accuracy ?? {};
  return `
    <div class="card">
      <div class="card__head card__head--tight">
        <div>
          <h3 class="card__title">${icon("globe")}${esc(t(lang, "disease.crossDomain"))}</h3>
          <p class="card__subtitle">${esc(t(lang, "disease.crossDomainHint"))}</p>
        </div>
      </div>
      <div class="mode-compare">${order.map(modeCard).join("")}</div>
      <hr class="divider" />
      <p class="card__kicker">${esc(t(lang, "disease.benchmark"))}</p>
      ${kvGrid([
        {
          label: t(lang, "model.proposed"),
          value: pct(shift.agrived_proposed_normalised),
          hint: t(lang, "disease.fieldShiftAcc"),
        },
        {
          label: t(lang, "model.baseline"),
          value: pct(shift.clean_baseline_raw),
          hint: t(lang, "disease.fieldShiftAcc"),
        },
      ])}
    </div>
  `;
}

function proseCard(title, iconName, body, lang) {
  const text = pick(body, lang);
  if (!text) return "";
  return `
    <div class="card">
      <div class="card__head card__head--tight">
        <h3 class="card__title">${icon(iconName)}${esc(title)}</h3>
      </div>
      <p class="small">${esc(text)}</p>
    </div>
  `;
}

/** Paint the right-hand result column for the disease module. */
export function renderDiseaseResult() {
  const root = qs("#disease-result");
  if (!root) return;
  const { diseaseResult, lang } = state;

  if (!diseaseResult) {
    root.innerHTML = emptyState({
      iconName: "scan",
      title: t(lang, "disease.emptyTitle"),
      body: t(lang, "disease.emptyBody"),
    });
    return;
  }

  root.innerHTML = `
    ${diagnosisCard(diseaseResult, lang)}
    <div class="split-2">${classScoreCard(diseaseResult, lang)}${severityCard(diseaseResult, lang)}</div>
    ${crossDomainCard(diseaseResult, lang)}
    ${leafStatsCard(diseaseResult, lang)}
    <div class="split-2">
      ${proseCard(t(lang, "disease.symptoms"), "doc", diseaseResult.symptoms, lang)}
      ${proseCard(t(lang, "disease.management"), "leaf", diseaseResult.management, lang)}
    </div>
    ${
      diseaseResult.advisories?.length
        ? `<div class="card">
             <div class="card__head card__head--tight">
               <h3 class="card__title">${icon("warning")}${esc(t(lang, "crop.advisories"))}</h3>
             </div>
             ${advisoryList(diseaseResult.advisories, lang)}
           </div>`
        : ""
    }
  `;
}

/* ------------------------------------------------------------------- init */
export function initDiseaseModule() {
  renderSamples();
  renderDropzone();
  renderDiseaseResult();

  const zone = qs("#leaf-dropzone");
  const input = qs("#leaf-input");

  zone?.addEventListener("click", (event) => {
    if (event.target.closest("[data-clear-selection]")) {
      event.stopPropagation();
      clearSelection();
      return;
    }
    if (event.target === input) return;
    input?.click();
  });

  zone?.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      input?.click();
    }
  });

  input?.addEventListener("change", () => {
    const file = input.files?.[0];
    if (file) setSelection(file);
    input.value = "";
  });

  ["dragenter", "dragover"].forEach((type) => {
    zone?.addEventListener(type, (event) => {
      event.preventDefault();
      zone.classList.add("is-active");
    });
  });

  ["dragleave", "dragend", "drop"].forEach((type) => {
    zone?.addEventListener(type, (event) => {
      event.preventDefault();
      zone.classList.remove("is-active");
    });
  });

  zone?.addEventListener("drop", (event) => {
    const file = event.dataTransfer?.files?.[0];
    if (file) setSelection(file);
  });

  qs("#leaf-samples")?.addEventListener("click", (event) => {
    const thumb = event.target.closest("[data-sample]");
    if (thumb) useSample(thumb.dataset.sample);
  });

  qsa("#leaf-mode .segmented__option").forEach((option) => {
    option.addEventListener("click", () => {
      const mode = option.dataset.mode;
      qsa("#leaf-mode .segmented__option").forEach((peer) => {
        peer.setAttribute("aria-pressed", String(peer === option));
      });
      update({ mode });
      if (state.selection) classify();
    });
  });

  qs("#leaf-submit")?.addEventListener("click", classify);

  // Keep the page from navigating away when a file is dropped outside the zone.
  ["dragover", "drop"].forEach((type) => {
    window.addEventListener(type, (event) => {
      if (!event.target.closest?.("#leaf-dropzone")) event.preventDefault();
    });
  });
}
