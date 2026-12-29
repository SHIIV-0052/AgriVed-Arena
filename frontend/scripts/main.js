/**
 * AgriVed frontend entry point.
 *
 * Responsibilities: boot the store, wire the shell (tabs + language switch),
 * load the static catalogues, and re-render every dynamic region whenever the
 * interface language changes.
 */

import { LANGUAGES, applyStaticTranslations } from "./i18n.js";
import { state, setLanguage, subscribe, update } from "./state.js";
import { api } from "./api.js";
import { esc, qs, qsa, t, toast } from "./ui.js";
import { initCropModule, renderCropFields, renderCropResult } from "./crop.js";
import { initDiseaseModule, renderDiseaseResult, renderSamples } from "./disease.js";
import { relabelModelCard, renderModelCard } from "./modelcard.js";

/* ------------------------------------------------------------------ shell */
function initLanguageSwitch() {
  const select = qs("#lang-select");
  if (!select) return;

  select.innerHTML = LANGUAGES.map(
    (language) =>
      `<option value="${esc(language.code)}" ${language.code === state.lang ? "selected" : ""}>${esc(
        language.label
      )}</option>`
  ).join("");

  select.addEventListener("change", () => setLanguage(select.value));
}

const TAB_TITLES = { crop: "nav.crop", disease: "nav.disease", model: "nav.model" };

/** Keep the browser tab title in sync with the active module and language. */
function updateDocumentTitle(tab = state.tab, lang = state.lang) {
  document.title = `${t(lang, TAB_TITLES[tab] ?? "nav.crop")} · AgriVed`;
}

function initTabs() {
  const tabs = qsa(".tab");
  const panels = {
    crop: qs("#panel-crop"),
    disease: qs("#panel-disease"),
    model: qs("#panel-model"),
  };

  const activate = (name, { focus = false } = {}) => {
    update({ tab: name });
    tabs.forEach((tab) => {
      const isActive = tab.dataset.panel === name;
      tab.setAttribute("aria-selected", String(isActive));
      tab.tabIndex = isActive ? 0 : -1;
      if (isActive && focus) tab.focus();
    });
    Object.entries(panels).forEach(([key, panel]) => {
      if (panel) panel.hidden = key !== name;
    });

    if (name === "model" && !state.modelCardLoaded) renderModelCard();
    window.history.replaceState(null, "", `#panel-${name}`);

    updateDocumentTitle(name);

    const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    window.scrollTo({ top: 0, behavior: reduceMotion ? "auto" : "smooth" });
  };

  tabs.forEach((tab) => {
    tab.addEventListener("click", () => activate(tab.dataset.panel));
    tab.addEventListener("keydown", (event) => {
      if (event.key !== "ArrowRight" && event.key !== "ArrowLeft") return;
      event.preventDefault();
      const index = tabs.indexOf(tab);
      const next = tabs[(index + (event.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length];
      activate(next.dataset.panel, { focus: true });
    });
  });

  const hash = window.location.hash.replace("#panel-", "");
  if (hash === "disease" || hash === "model") activate(hash);
  else updateDocumentTitle("crop");
}

/* ------------------------------------------------------------- data loading */
async function loadCatalogues() {
  const [fields, samples, diseases] = await Promise.all([
    api.cropFields().catch(() => ({ fields: [] })),
    api.samples().catch(() => []),
    api.diseases().catch(() => ({ diseases: [] })),
  ]);

  update({
    fields: fields.fields ?? [],
    samples: samples ?? [],
    diseases: diseases.diseases ?? [],
  });

  renderCropFields();
  renderSamples();
}

/* ------------------------------------------------------------- re-rendering */
function initialRender() {
  applyStaticTranslations(document, state.lang);
  initCropModule();
  initDiseaseModule();
  renderModelCard({ force: false });
}

subscribe((current, changed) => {
  if (changed.has("lang")) {
    applyStaticTranslations(document, current.lang);
    const select = qs("#lang-select");
    if (select && select.value !== current.lang) select.value = current.lang;

    renderCropFields();
    renderCropResult();
    renderSamples();
    renderDiseaseResult();
    relabelModelCard();
    updateDocumentTitle(current.tab, current.lang);
    const zone = qs("#leaf-dropzone");
    if (zone) {
      const submit = qs("#leaf-submit");
      if (submit) submit.disabled = !current.selection;
    }
  }

  if (changed.has("cropResult")) renderCropResult();
  if (changed.has("diseaseResult") || changed.has("selection")) renderDiseaseResult();
});

/* --------------------------------------------------------------------- boot */
async function boot() {
  initLanguageSwitch();
  initTabs();
  initialRender();

  try {
    const [appInfo, health] = await Promise.all([api.appInfo(), api.health()]);
    update({ appInfo, ready: true });
    const stamp = qs("#build-stamp");
    if (stamp) {
      stamp.textContent = `${appInfo.name} v${appInfo.version} · ${health.models?.crop_model?.size_mb ?? "—"} MB crop model`;
    }
  } catch (error) {
    toast(error?.message ?? String(error), { type: "error" });
  }

  await loadCatalogues().catch((error) => {
    toast(error?.message ?? String(error), { type: "error" });
  });

  renderCropResult();
}

// Expose a tiny debug surface for the tests and for manual console work.
window.AgriVed = { state, t };

boot();
