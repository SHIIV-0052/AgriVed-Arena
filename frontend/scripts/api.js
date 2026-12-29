/**
 * Typed-ish wrapper around the AgriVed HTTP API.
 *
 * Every call funnels through `request()` so error shapes, timeouts and JSON
 * parsing behave identically everywhere in the UI.
 */

export class ApiError extends Error {
  constructor(message, { code = "request_failed", status = 0, details = null } = {}) {
    super(message);
    this.name = "ApiError";
    this.code = code;
    this.status = status;
    this.details = details;
  }
}

const JSON_HEADERS = { "Content-Type": "application/json" };

async function request(path, { method = "GET", body, signal } = {}) {
  const init = { method, signal, headers: {} };

  if (body instanceof FormData) {
    init.body = body;
  } else if (body !== undefined) {
    init.headers = { ...JSON_HEADERS };
    init.body = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(path, init);
  } catch (error) {
    if (error?.name === "AbortError") throw error;
    throw new ApiError("Cannot reach the AgriVed server. Check the connection and retry.", {
      code: "network_error",
    });
  }

  const contentType = response.headers.get("content-type") ?? "";
  const payload = contentType.includes("application/json")
    ? await response.json().catch(() => null)
    : null;

  if (!response.ok) {
    const detail = payload?.error ?? {};
    throw new ApiError(detail.message ?? `Request failed with status ${response.status}.`, {
      code: detail.code ?? "http_error",
      status: response.status,
      details: detail.details ?? null,
    });
  }

  return payload;
}

export const api = {
  health: () => request("/api/health"),
  appInfo: () => request("/api/app-info"),
  cropFields: () => request("/api/crop-fields"),
  crops: () => request("/api/crops"),
  diseases: () => request("/api/diseases"),
  samples: () => request("/api/samples"),
  modelCard: () => request("/api/model-card"),

  /** @param {{N:number,P:number,K:number,temperature:number,humidity:number,ph:number,rainfall:number,top_k?:number,sensor_noise?:number,seed?:number}} payload */
  recommendCrop: (payload) => request("/api/crop/recommend", { method: "POST", body: payload }),

  /** @param {File|Blob} file @param {"normalised"|"raw"} mode */
  classifyImage: (file, mode) => {
    const form = new FormData();
    form.append("file", file, file.name ?? "leaf.jpg");
    form.append("mode", mode);
    return request("/api/disease/classify", { method: "POST", body: form });
  },

  /** Fetch a bundled demo leaf and classify it through the same upload path. */
  classifySample: async (sampleId, mode) => {
    const response = await fetch(`/assets/samples/${sampleId}.jpg`);
    if (!response.ok) {
      throw new ApiError("That demo leaf could not be loaded.", { code: "sample_missing" });
    }
    const blob = await response.blob();
    const file = new File([blob], `${sampleId}.jpg`, { type: "image/jpeg" });
    return api.classifyImage(file, mode);
  },
};
