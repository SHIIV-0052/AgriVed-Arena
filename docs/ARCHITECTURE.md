# AgriVed — architecture note

This document explains *why* the system is built the way it is. It is intended to accompany
the paper/project report.

## 1. Problem framing

A smallholder needs two very different answers from the same phone:

1. **What should I sow?** — a decision over tabular, noisy, low-cost sensor data.
2. **What is wrong with my maize?** — a decision over a single image whose capture device,
   lighting and background are unknown.

Both are *decision support under distribution shift*. The architecture therefore treats
robustness as a first-class component rather than a data-cleaning afterthought:

| Shift | Where it enters | Mitigation |
| --- | --- | --- |
| probe/weather noise | crop features | noise-injected training, per-feature σ expressed in population-std units |
| sensor noise, recompression | leaf images | augmentation with Gaussian/shot noise and JPEG round-trips |
| camera white balance, exposure, blur | leaf images | gray-world balance + CLAHE + reference moment matching at inference |
| device/background bias | leaf images | training over both raw and normalised descriptors (domain-agnostic learner) |

## 2. Request lifecycle

### Crop recommendation

```
POST /api/crop/recommend
  → pydantic validation against agronomic bounds (± unit-aware)
  → measured vector x (7-d)
  → optional reproducible noise: x' = x + ε · σ · std(feature)   [seed exposed to the client]
  → ensemble.predict_proba(x')  → 22-class posterior
  → ranking (top-k) + confidence + entropy
  → explanation: z = (x − μ_crop) / σ_crop, top-3 |z|
  → OOD check: ‖(x' − μ_crop) / σ‖₂ vs the 95th percentile of training distances
  → rule engine over the *measured* (unperturbed) context
  → response: prediction, ranking, explanation, profile, advisories, diagnostics, model card
```

Design choices worth defending:

* Advisories always use the **measured** values, never the perturbed ones — the noise
  simulation is an evaluation tool, not a sensor model.
* Confidence, entropy and centroid distance are returned together so the UI can show
  *why* a result is uncertain instead of a bare probability.
* Ranking is not truncated server-side to hide alternatives: the top-3 (configurable up to 5)
  is returned with the full class posterior available for the model card.

### Maize disease

```
POST /api/disease/classify (multipart)
  → size/type gate → decode (EXIF-aware, alpha-flattened) → 128×128 float RGB
  → interpretable leaf statistics (leaf ratio, lesion load, chlorosis, saturation)
  → branch A: raw  → descriptor(412) → pipeline A
    branch B: normalise(gray-world → CLAHE → reference match) → descriptor(412) → pipeline B
  → both posteriors returned; one is designated primary by the requested mode
  → severity heuristic = class weight × (0.55 + 0.45 · lesion load) × (0.6 + 0.4 · confidence)
  → management + symptoms from the trilingual knowledge base
```

Running **both** branches costs ~35 ms extra but turns an invisible modelling assumption into
a visible, testable output. If the two branches disagree, the UI shows it.

## 3. Model choices

### Crop: soft-voting ensemble

* Three families (bagged RF, extremely randomised trees, boosted trees) fail differently on
  tabular agronomic data; soft voting averages calibrated posteriors and adds ~0.3 pt over the
  best single model at this size.
* Trees need no feature scaling, are robust to the heavy-tailed rainfall/K distributions and
  let the whole artefact stay at 16 MB after depth capping + LZMA.

### Maize: frozen descriptor + RBF-SVM

A small CNN trained on 2.5 k lab images would overfit the lab *background*, which is precisely
the failure mode the cross-domain evaluation measures. The frozen descriptor instead encodes
colour/texture/lesion physics that transfers, and the RBF-SVM on 412 dimensions trains in
seconds, predicts in ~10 ms on a CPU and needs no GPU at the edge. The trade-off is a lower
clean-data ceiling (86 % vs. 91.9 % for a lab-tuned pipeline) — reported, not hidden.

## 4. Experiment protocol (`ml/`)

| Model | Training signal | Inference |
| --- | --- | --- |
| M1 clean baseline | clean images, raw descriptor | raw |
| M2 noise-robust | clean + augmented images, raw descriptor | raw |
| **M3 AgriVed** | clean + augmented × {raw, normalised} descriptors | normalised (primary), raw (secondary) |

Evaluation grid: 4 conditions (clean, sensor noise σ0.03, σ0.06, simulated field shift) ×
2 pre-processing modes × 3 models, on the same stratified 838-image hold-out split.
The crop experiment mirrors this with 5 noise levels × 5 draws.

Every number in the app's model card is read from `models/metrics.json`, which the training
scripts write. Nothing is hard-coded in the UI.

## 5. Frontend architecture

* **No framework, no CDN.** Nine ES modules (~1 700 lines) + four CSS layers are served from
  the same origin as the API, so the app runs behind a village router with no internet.
* `state.js` is a 70-line observable store; components subscribe and repaint only their own
  subtree. Language switching re-renders without refetching because the API already returned
  every language.
* Design tokens (`tokens.css`) keep colour, spacing and elevation consistent; the palette is
  a green/earth system with AA-contrast text on every surface.
* Accessibility: real `<button>`s, `role="tablist"` with arrow-key navigation, `aria-live`
  result regions, keyboard-operable dropzone, visible focus rings, reduced-motion support.

## 6. Error and failure handling

| Failure | Behaviour |
| --- | --- |
| artefact missing / corrupt | `503 model_not_ready` with the exact path and the command to run |
| out-of-range reading | `422 validation_error` with field-level details |
| undecodable or oversized image | `422 invalid_image` |
| unknown demo sample | `404 not_found` |
| unexpected exception | `500 internal_error`, logged with a stack trace, generic message to the client |

Every response carries `X-Process-Time-ms`; requests over 1.5 s are logged as warnings so that
a slow inference on a district server is visible before users complain.

## 7. Deployment notes

* Single process serves API + UI; `--workers N` is supported when the box has RAM for N copies
  of the artefacts (crop 16 MB, maize 8.7 MB resident).
* Deterministic paths: everything resolves from `backend/config.py`, so the service can be
  started from any working directory or container entrypoint.
* Retraining is offline by design: `make train` regenerates artefacts, metrics and the results
  report; the API hot-reloads them on restart only (no surprise mid-request swaps).
* The datasets live in `~/.cache/agrived` and are excluded from version control; the shipped
  `models/` directory is the only large binary in the repository.

## 8. What would change with more data

1. Replace the crop dataset with district-level soil-health records and add a calibration
   layer per agro-climatic zone (the current priors are national).
2. Collect ~500 field photographs per maize class on the target phones and fine-tune the SVM
   (or distil into a small CNN) — the experiment grid in `ml/train_disease.py` then measures
   the real domain gap instead of a simulated one.
3. Move the knowledge base to a reviewed, versioned content store with extension-officer
   sign-off per string, keyed by the same `{en, hi, ta}` contract used today.
