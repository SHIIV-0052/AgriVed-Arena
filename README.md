# AgriVed

**Noise-Robust Crop Recommendation and Cross-Domain Maize Disease Classification within a Proposed Multilingual Agricultural Decision Support Architecture**

AgriVed is a complete, runnable reference implementation of that architecture: a FastAPI
backend that serves two trained scikit-learn models, and a dependency-free multilingual
frontend (English · हिन्दी · தமிழ்) that turns soil readings and a single phone photo of a
maize leaf into a ranked crop recommendation and a disease diagnosis with management advice.

```
┌──────────────────────────────────────────────────────────────────────────────┐
│  Frontend (vanilla ES modules, no CDN, served from the same origin)          │
│  Crop advisor · Maize leaf doctor · Model & research · EN/HI/TA switcher     │
└───────────────────────────────┬──────────────────────────────────────────────┘
                                │ JSON / multipart over /api
┌───────────────────────────────▼──────────────────────────────────────────────┐
│  FastAPI service (backend/)                                                  │
│   routes_crop  ──► CropService   ──► RF + ExtraTrees + HistGB ensemble        │
│   routes_disease ─► DiseaseService ─► frozen 412-d descriptor + RBF-SVM       │
│   routes_meta  ──► catalogues, model card, health                            │
│   core/noise.py (probe + sensor noise) · core/domain_adapt.py (gray-world,    │
│   CLAHE, reference matching) · core/knowledge.py (trilingual advisories)      │
└───────────────────────────────┬──────────────────────────────────────────────┘
                                │ joblib artefacts
┌───────────────────────────────▼──────────────────────────────────────────────┐
│  Training pipeline (ml/)  ──►  models/crop_model.joblib, disease_model.joblib  │
│  datasets.py · augment.py · train_crop.py · train_disease.py · evaluate.py    │
└──────────────────────────────────────────────────────────────────────────────┘
```

## Screens

| Crop advisor | Maize leaf doctor | Model & research |
| --- | --- | --- |
| ![Crop advisor](docs/screenshots/crop-advisor.png) | ![Maize leaf doctor](docs/screenshots/maize-leaf-doctor.png) | ![Model & research](docs/screenshots/model-research.png) |

Each of the three modules is its own page: its own header (title, description and metric
chips), its own colour accent and its own tool. Hindi/Tamil switch every label, chip,
advisory and symptom description instantly. `docs/screenshots/` also holds a Hindi capture
and a phone-width capture.

---

## 1. Quick start

```bash
git clone <this-repo> agrived && cd agrived
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt                   # runtime + training + tests

python run.py                                        # http://localhost:8000
```

The repository already ships trained artefacts in `models/`, so the app starts without
training. To rebuild everything from scratch:

```bash
make train        # crop (~40 s) → maize (~5 min on 2 cores) → demo images → report
make test         # 34 unit + API tests
make serve        # same as python run.py
```

Open <http://localhost:8000> for the app and <http://localhost:8000/api/docs> for the
generated OpenAPI documentation (the Swagger UI pulls its JS/CSS from a CDN — the product UI
itself has zero external dependencies and works fully offline).

> Datasets are downloaded on demand into `~/.cache/agrived` (≈120 MB) the first time a
> training script runs; they are never committed and never part of the runtime image.

---

## 2. What each module actually does

### 2.1 Crop recommendation (noise-robust)

| | |
| --- | --- |
| Input | N, P, K (kg/ha), temperature (°C), humidity (%), pH, rainfall (mm) |
| Output | ranked crop list with probabilities, top-3 by default |
| Model | soft-voting ensemble: RandomForest + ExtraTrees + HistGradientBoosting (400 trees each family, depth-capped, LZMA-compressed artefact ≈ 16 MB) |
| Data | public 2 200-row, 22-class agronomic dataset (1 650 train / 550 test, stratified) |
| Robustness | the deployed model is trained on the clean data **plus** three Gaussian probe-noise replicas (σ uniform in 2–20 % of each feature's standard deviation) |

Why it matters: in the field, NPK values come from colorimetric kits and consumer weather
stations, so a model tuned on pristine data degrades exactly where it is used. Measured on
the held-out split (`docs/results.md`):

| noise σ | clean baseline | AgriVed | Δ |
| --- | --- | --- | --- |
| 0.00 | 99.5 % | 98.9 % | −0.5 pt |
| 0.10 | 96.4 % | 98.2 % | +1.8 pt |
| 0.20 | 86.1 % | 93.5 % | +7.3 pt |
| 0.35 | 68.1 % | 80.6 % | +12.5 pt |

The UI exposes the same experiment interactively: the *Simulated sensor noise* slider
perturbs the values you typed (reproducibly, via a seeded RNG) and reports both the
perturbed vector and the accuracy the model achieves at that noise level.

### 2.2 Maize leaf disease (cross-domain)

| | |
| --- | --- |
| Input | one leaf photo (JPEG/PNG/WebP/BMP, ≤ 8 MB) |
| Classes | common rust, gray leaf spot, northern leaf blight, healthy |
| Descriptor | 412-d hybrid: RGB/HSV moments, hue-sat-val histograms, excess-green index, uniform-LBP texture, GLCM statistics at 2 distances × 4 angles, HOG, lesion geometry |
| Model | StandardScaler + RBF-SVM (C = 10, balanced classes, Platt-calibrated) |
| Data | PlantVillage maize subset — 3 350 images, 2 512 train / 838 test, stratified |
| Cross-domain | training mixes raw **and** domain-normalised descriptors of clean **and** augmented images; inference normalises with gray-world white balance → CLAHE on LAB-L → reference colour matching |

Measured accuracy (raw / normalised), from `docs/results.md`:

| model | clean | noise σ0.03 | noise σ0.06 | field shift |
| --- | --- | --- | --- | --- |
| M1 · clean baseline | 91.9 / 36.4 | 64.1 / 28.0 | 59.6 / 28.0 | 52.4 / 28.5 |
| M2 · noise-robust | 91.0 / 46.2 | 83.2 / 28.4 | 86.0 / 28.4 | 52.9 / 30.1 |
| **M3 · AgriVed** | 87.5 / **86.4** | 82.6 / 69.1 | 85.6 / 76.8 | 56.7 / **71.4** |

Field-shift accuracy improves from **52.4 % → 71.4 %** (+19 points) at the cost of ~4.5 points
of clean accuracy — an explicit robustness/accuracy trade-off that the model card reports
rather than hides. The API returns *both* the raw and the normalised prediction for every
upload so the effect is visible per image.

### 2.3 Multilingual advisory layer

* The backend returns every user-facing string as `{ "en": …, "hi": …, "ta": … }`, so the
  frontend can switch language instantly without another request.
* 22 crop dossiers (names, scientific name, family, season), 4 disease dossiers (symptoms +
  management), 10 soil/climate rules and 5 canned advisories are all trilingual.
* Interface copy lives in `frontend/scripts/i18n.js`; the agronomic copy lives in
  `backend/core/knowledge.py`. Add a language by adding one dictionary in each.

---

## 3. Project layout

```
agrived/
├── run.py                     # uvicorn entry point
├── backend/
│   ├── app.py                 # FastAPI factory, error handlers, static mount
│   ├── config.py              # paths, feature contract, bounds, settings
│   ├── schemas.py             # pydantic request/response contracts
│   ├── api/
│   │   ├── routes_meta.py     # health, catalogues, model card, samples
│   │   ├── routes_crop.py     # POST /api/crop/recommend
│   │   └── routes_disease.py  # POST /api/disease/classify[/-sample]
│   ├── core/
│   │   ├── image_features.py  # 412-d descriptor + interpretable leaf stats
│   │   ├── domain_adapt.py    # gray-world, CLAHE, reference matching
│   │   ├── noise.py           # probe noise + simulated field capture
│   │   ├── crop_service.py    # prediction, explanation, OOD check, advisories
│   │   ├── disease_service.py # dual-mode inference + severity estimate
│   │   ├── knowledge.py       # trilingual crop/disease/rule knowledge base
│   │   └── model_registry.py  # lazy, thread-safe artefact loading
│   └── utils/                 # logging, typed errors
├── ml/
│   ├── datasets.py            # download + validate both datasets
│   ├── augment.py             # photometric/geometric augmentation
│   ├── train_crop.py          # clean vs noise-robust experiment
│   ├── train_disease.py       # M1/M2/M3 cross-domain experiment
│   ├── evaluate.py            # metrics.json → docs/results.md
│   └── make_samples.py        # export demo leaf images
├── models/                    # crop_model.joblib, disease_model.joblib, metrics.json
├── data/raw/                  # crop_recommendation.csv (~100 KB)
├── frontend/
│   ├── index.html
│   ├── styles/{tokens,base,layout,components}.css
│   └── scripts/{main,state,api,ui,i18n,crop,disease,modelcard}.js
├── tests/                     # 34 pytest tests (features, service, API, content)
└── docs/{ARCHITECTURE.md,results.md}
```

---

## 4. API surface

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/health` | liveness + artefact availability |
| GET | `/api/app-info` | version, languages, capability flags |
| GET | `/api/crops`, `/api/diseases` | trilingual catalogues |
| GET | `/api/crop-fields` | input bounds, units, dataset means |
| GET | `/api/samples` | bundled demo leaf images |
| GET | `/api/model-card` | full experiment matrix + limitations |
| POST | `/api/crop/recommend` | ranked crops, explanation, advisories, diagnostics |
| POST | `/api/disease/classify` | multipart leaf photo → diagnosis in both modes |
| POST | `/api/disease/classify-sample/{id}` | same, for a bundled demo image |

Example:

```bash
curl -s -X POST http://localhost:8000/api/crop/recommend \
  -H 'content-type: application/json' \
  -d '{"N":90,"P":42,"K":43,"temperature":24.5,"humidity":82,"ph":6.5,"rainfall":202.9,
       "sensor_noise":0.15,"seed":7,"top_k":3}' | jq '.prediction.names, .diagnostics'
```

```bash
curl -s -X POST http://localhost:8000/api/disease/classify \
  -F file=@frontend/assets/samples/northern_leaf_blight_1.jpg -F mode=normalised \
  | jq '.prediction.names, .severity.band, .cross_domain.modes'
```

---

## 5. Engineering notes

* **Single source of descriptors.** `backend/core/image_features.py` is imported by both the
  training scripts and the serving code, so offline and online features cannot drift.
* **Deterministic, cached training.** Feature extraction is memoised in
  `~/.cache/agrived/features/*.npz`; re-running `train_disease.py` reuses them (delete the
  folder after changing the descriptor).
* **Fail loudly.** Requests are validated against agronomic bounds, images against size and
  decodability, artefacts against a schema version; all errors come back as
  `{"error": {"code", "message", "details"}}`.
* **Explainability.** Crop results include z-score deviations from the predicted crop's
  training window; disease results include leaf/lesion measurements, a transparent severity
  heuristic and both pre-processing verdicts.
* **Small artefacts.** Tree depth is capped and models are LZMA-compressed (crop 16 MB,
  maize 8.7 MB) so the service fits a district server with a metered connection.
* **No CDNs.** Fonts, icons (inline SVG sprite) and styles are local; the UI works offline
  behind a village router.

---

## 6. Limitations (also served at `/api/model-card`)

* Advisories are decision support — not a substitute for a soil test or an extension officer.
* The crop model is trained on a public dataset; local soil series can shift the priors.
* Maize validation uses PlantVillage imagery with **simulated** field shift, not a
  district-level field trial. Real field photos remain the next validation step.
* Pesticide dosages must always be confirmed against the current label and local regulations.
* Hindi and Tamil copy was written for farmer readability and should be reviewed by local
  extension staff before a public rollout.

## 7. Licence & data attribution

Code: MIT. Datasets: the crop-recommendation CSV is a widely redistributed public dataset;
the maize images are the PlantVillage maize subset (public research dataset). Please cite the
respective dataset authors if you use this project in academic work.
