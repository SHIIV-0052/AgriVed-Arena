/**
 * Minimal observable store. No framework: components subscribe and re-render
 * the subtree they own, which keeps the bundle small enough for a 2G village
 * connection.
 */

import { DEFAULT_LANGUAGE } from "./i18n.js";

const LANG_STORAGE_KEY = "agrived.lang";

function readStoredLanguage() {
  try {
    const stored = window.localStorage.getItem(LANG_STORAGE_KEY);
    return stored === "en" || stored === "hi" || stored === "ta" ? stored : DEFAULT_LANGUAGE;
  } catch {
    return DEFAULT_LANGUAGE;
  }
}

export const state = {
  lang: readStoredLanguage(),
  tab: "crop",
  ready: false,
  fields: [],
  samples: [],
  diseases: [],
  appInfo: null,
  cropResult: null,
  cropPending: false,
  diseaseResult: null,
  diseasePending: false,
  modelCard: null,
  modelCardLoaded: false,
  sensorNoise: 0,
  mode: "normalised",
  /** @type {{file: File, url: string, name: string, sampleId?: string}|null} */
  selection: null,
};

const listeners = new Set();

export function subscribe(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function emit(changed) {
  listeners.forEach((listener) => listener(state, changed));
}

/** Merge a patch into the store and notify subscribers. */
export function update(patch) {
  const changed = new Set(Object.keys(patch));
  Object.assign(state, patch);
  emit(changed);
}

export function setLanguage(lang) {
  if (lang === state.lang) return;
  try {
    window.localStorage.setItem(LANG_STORAGE_KEY, lang);
  } catch {
    /* storage may be blocked; language simply will not persist */
  }
  update({ lang });
}

/** Revoke a preview object URL when it is replaced, to avoid memory leaks. */
export function releaseSelection() {
  if (state.selection?.url?.startsWith("blob:")) {
    URL.revokeObjectURL(state.selection.url);
  }
}
