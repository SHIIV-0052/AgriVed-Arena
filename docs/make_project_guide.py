"""Build the AgriVed presentation and viva guide PDF."""

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


OUTPUT = "docs/AgriVed_Project_Guide.pdf"
GREEN = colors.HexColor("#214d36")
INK = colors.HexColor("#202920")
MUTED = colors.HexColor("#5c685d")
PALE = colors.HexColor("#eef3eb")
LINE = colors.HexColor("#d9e1d7")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(
    name="CoverTitle", parent=styles["Title"], fontName="Helvetica-Bold",
    fontSize=29, leading=34, textColor=GREEN, alignment=TA_CENTER, spaceAfter=12,
))
styles.add(ParagraphStyle(
    name="CoverSub", parent=styles["Normal"], fontSize=12, leading=18,
    textColor=MUTED, alignment=TA_CENTER, spaceAfter=8,
))
styles.add(ParagraphStyle(
    name="Section", parent=styles["Heading1"], fontName="Helvetica-Bold",
    fontSize=17, leading=21, textColor=GREEN, spaceBefore=7, spaceAfter=9,
))
styles.add(ParagraphStyle(
    name="Subsection", parent=styles["Heading2"], fontName="Helvetica-Bold",
    fontSize=11, leading=14, textColor=GREEN, spaceBefore=8, spaceAfter=4,
))
styles.add(ParagraphStyle(
    name="BodyClean", parent=styles["BodyText"], fontSize=9.3, leading=13,
    textColor=INK, spaceAfter=5,
))
styles.add(ParagraphStyle(
    name="Small", parent=styles["BodyText"], fontSize=8, leading=10.5,
    textColor=MUTED, spaceAfter=3,
))
styles.add(ParagraphStyle(
    name="BulletClean", parent=styles["BodyText"], fontSize=9, leading=12,
    textColor=INK, leftIndent=12, firstLineIndent=-8, spaceAfter=3,
))
styles.add(ParagraphStyle(
    name="Cell", parent=styles["BodyText"], fontSize=8, leading=10,
    textColor=INK, spaceAfter=0,
))
styles.add(ParagraphStyle(
    name="CellHead", parent=styles["BodyText"], fontName="Helvetica-Bold",
    fontSize=8, leading=10, textColor=colors.white, spaceAfter=0,
))


def p(text, style="BodyClean"):
    return Paragraph(text, styles[style])


def bullet(text):
    return p("&#8226; " + text, "BulletClean")


def table(rows, widths):
    cooked = []
    for row_index, row in enumerate(rows):
        cell_style = "CellHead" if row_index == 0 else "Cell"
        cooked.append([p(str(cell), cell_style) for cell in row])
    t = Table(cooked, colWidths=widths, repeatRows=1, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GREEN),
        ("BACKGROUND", (0, 1), (-1, -1), colors.white),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, PALE]),
        ("GRID", (0, 0), (-1, -1), 0.45, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return t


def footer(canvas, doc):
    canvas.saveState()
    width, _ = A4
    canvas.setStrokeColor(LINE)
    canvas.line(18 * mm, 15 * mm, width - 18 * mm, 15 * mm)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(18 * mm, 10 * mm, "AgriVed | Project presentation and viva guide")
    canvas.drawRightString(width - 18 * mm, 10 * mm, str(doc.page))
    canvas.restoreState()


story = [
    Spacer(1, 30 * mm),
    p("AgriVed", "CoverTitle"),
    p("Project Presentation and Viva Guide", "CoverSub"),
    Spacer(1, 5 * mm),
    p("Noise-robust crop recommendation and maize leaf disease classification", "CoverSub"),
    Spacer(1, 16 * mm),
    table([
        ["At a glance", "Project facts"],
        ["Purpose", "A browser-based agricultural decision-support prototype."],
        ["Main tasks", "Recommend crops from soil and climate readings; classify four maize leaf conditions from an image."],
        ["Languages", "Python, JavaScript, HTML, and CSS; farmer-facing copy in English, Hindi, and Tamil."],
        ["Architecture", "FastAPI backend and static frontend served from one local web server."],
    ], [35 * mm, 115 * mm]),
    Spacer(1, 18 * mm),
    p("Use this guide to explain the implementation, describe the results accurately, and prepare for common viva questions.", "CoverSub"),
    PageBreak(),

    p("1. What the project does", "Section"),
    p("AgriVed combines two agricultural tools in one web application. The crop advisor accepts seven measurements: nitrogen (N), phosphorus (P), potassium (K), temperature, humidity, pH, and rainfall. It ranks suitable crops and returns explanations and agronomic advisories."),
    p("The maize leaf module accepts a JPEG, PNG, WebP, or BMP image and predicts one of four classes: common rust, gray leaf spot, northern leaf blight, or healthy. It also reports confidence, image measurements, a severity estimate, and management guidance."),
    p("The application supports English, Hindi, and Tamil. The interface is served locally by the same FastAPI application as the API, so the main app does not need a separate frontend server or a third-party CDN."),
    p("2. Languages and technologies", "Section"),
    table([
        ["Technology", "Role in AgriVed"],
        ["Python", "Backend, model training and inference, validation, and server startup."],
        ["FastAPI + Pydantic", "HTTP API routes, request validation, response schemas, and interactive API documentation."],
        ["Uvicorn", "ASGI server that runs the FastAPI application."],
        ["scikit-learn", "Crop ensemble and maize disease classification pipelines."],
        ["NumPy + SciPy", "Numerical arrays and scientific operations used in data and feature processing."],
        ["scikit-image + Pillow", "Image decoding, preprocessing, and handcrafted image feature extraction."],
        ["joblib", "Loading and storing trained model artefacts."],
        ["HTML + CSS", "Page structure, responsive layout, styling, and light/dark themes."],
        ["JavaScript ES modules", "Frontend state, API calls, tabs, form interactions, rendering, and translations. No frontend framework is used."],
    ], [43 * mm, 107 * mm]),
    Spacer(1, 4 * mm),
    p("Useful viva distinction: Python is the primary backend and machine-learning language. JavaScript powers the browser interface. HTML and CSS describe and style that interface; they are not programming languages in the same sense as Python or JavaScript.", "Small"),
    PageBreak(),

    p("3. Architecture and request flow", "Section"),
    table([
        ["Layer", "What happens"],
        ["Browser UI", "The static frontend collects measurements or a leaf image, sends requests, and displays results."],
        ["FastAPI routes", "Routes under /api validate input and dispatch crop, disease, or metadata requests."],
        ["Services and core", "Python service modules prepare features, run inference, calculate diagnostics, and assemble advisories."],
        ["Model artefacts", "Pretrained joblib files are loaded from the project's models directory."],
    ], [38 * mm, 112 * mm]),
    p("Crop request flow", "Subsection"),
    p("The API validates the seven values against configured bounds. It optionally applies reproducible simulated sensor noise, runs a soft-voting ensemble, ranks the crop classes, and returns diagnostics such as confidence, feature deviations, and an out-of-distribution check."),
    p("Maize image request flow", "Subsection"),
    p("The API checks file type and size, decodes the image, and resizes it to 128 by 128 pixels. The image feature extractor produces a 412-dimensional descriptor combining colour, texture, shape, and lesion measurements. Raw and domain-normalised processing results can both be returned."),
    p("Main API endpoints", "Subsection"),
    table([
        ["Endpoint", "Purpose"],
        ["GET /api/health", "Service and model readiness."],
        ["GET /api/docs", "Interactive Swagger UI for the API."],
        ["POST /api/crop/recommend", "Crop ranking from soil and climate values."],
        ["POST /api/disease/classify", "Disease prediction from an uploaded leaf image."],
        ["GET /api/crops and /api/diseases", "Crop and disease catalogues with multilingual content."],
    ], [60 * mm, 90 * mm]),
    p("4. Machine-learning methods and data", "Section"),
    p("Crop model", "Subsection"),
    p("A soft-voting ensemble combines Random Forest, Extra Trees, and HistGradientBoosting classifiers. Training uses a 2,200-row crop dataset with 22 crop classes, split into 1,650 training and 550 test examples. Noise-augmented training is intended to improve performance when measurements are imperfect."),
    p("Maize disease model", "Subsection"),
    p("The disease pipeline uses a 412-feature handcrafted descriptor followed by a StandardScaler and RBF-kernel Support Vector Machine. The documented dataset contains 3,350 images across four classes: 2,512 train and 838 held-out test images. Image normalisation includes gray-world white balance, CLAHE contrast adjustment, and reference colour matching."),
    p("Why not claim this is a deep-learning CNN?", "Subsection"),
    p("The implemented disease classifier is a feature-based SVM pipeline, not a convolutional neural network. This is an intentional project design choice: the compact descriptor and CPU-friendly SVM are practical for a small prototype and make colour, texture, and lesion measurements inspectable. The trade-off is that performance and generalisation still need real field validation."),
    PageBreak(),

    p("5. Results to present carefully", "Section"),
    table([
        ["Experiment", "Reported result", "How to explain it"],
        ["Crop, clean test", "98.9% AgriVed accuracy; 100.0% top-3 accuracy.", "The correct crop is among the three recommendations for all examples in this held-out split."],
        ["Crop, noise sigma 0.20", "93.5% AgriVed vs 86.1% clean baseline.", "Noise-robust training helps under moderate simulated measurement noise."],
        ["Crop, noise sigma 0.35", "80.6% AgriVed vs 68.1% clean baseline.", "The benefit is larger under stronger simulated noise, but accuracy still falls."],
        ["Maize, clean, normalised", "86.4% for AgriVed M3.", "This is lower than the 91.9% raw clean baseline, showing a robustness trade-off."],
        ["Maize, simulated field shift, normalised", "71.4% AgriVed M3 vs 28.5% baseline normalised result; raw baseline is 52.4%.", "State the compared modes clearly: the headline 52.4 to 71.4 comparison crosses raw baseline and normalised AgriVed results."],
    ], [38 * mm, 48 * mm, 64 * mm]),
    Spacer(1, 4 * mm),
    p("Accuracy values come from the repository's held-out evaluation report. The disease field shift is simulated, not a district-level field trial. Do not present it as proven real-world farm accuracy. The disease table reports raw and normalised modes as a pair, so name the mode when quoting a value.", "Small"),
    p("6. Suggested presentation flow", "Section"),
    table([
        ["Slide", "What to cover"],
        ["1. Title and problem", "Smallholder decisions involve uncertain soil readings and variable leaf photos."],
        ["2. Objectives", "Give crop recommendations and maize disease support through one multilingual app."],
        ["3. Technology stack", "Python/FastAPI and ML on the backend; HTML/CSS/JavaScript in the browser."],
        ["4. System architecture", "Show browser to API to service to model, then results back to the UI."],
        ["5. Crop advisor", "Inputs, ensemble model, ranking, explanation, and noise experiment."],
        ["6. Disease classifier", "Image preprocessing, 412 features, SVM, four classes, and dual processing modes."],
        ["7. Results and limitations", "Present held-out metrics, robustness trade-offs, simulated field shift, and limitations."],
        ["8. Demo and conclusion", "Run a crop recommendation and sample leaf classification; close with future field-data validation."],
    ], [38 * mm, 112 * mm]),
    PageBreak(),

    p("7. Viva questions and short answers", "Section"),
    p("Q1. What problem does AgriVed solve?", "Subsection"),
    p("It provides two forms of agricultural decision support: ranked crop suggestions from soil and climate measurements, and maize leaf condition classification from an image."),
    p("Q2. Which languages are used?", "Subsection"),
    p("Python is used for the backend and ML. JavaScript ES modules implement the browser behaviour. HTML and CSS build the frontend. The user interface and agronomic messages support English, Hindi, and Tamil."),
    p("Q3. Why FastAPI?", "Subsection"),
    p("FastAPI gives the project typed request and response handling, validation through Pydantic, and generated OpenAPI documentation. Uvicorn runs the ASGI app."),
    p("Q4. What is soft voting?", "Subsection"),
    p("Each model produces class probabilities. Soft voting averages those probabilities and selects or ranks classes using the combined scores. Different tree families can capture different patterns."),
    p("Q5. What does the 412-dimensional descriptor contain?", "Subsection"),
    p("It combines colour statistics and histograms, excess-green information, local texture, GLCM texture, HOG, and lesion geometry. This is the numeric representation given to the SVM."),
    p("Q6. What is domain normalisation?", "Subsection"),
    p("It attempts to reduce differences caused by camera white balance, contrast, and colour response using gray-world balancing, CLAHE, and reference colour matching. It cannot remove every real-world shift."),
    p("Q7. Why is simulated sensor noise included?", "Subsection"),
    p("It lets the project measure how crop recommendations change when inputs are perturbed. The noise is a controlled experiment, not a replacement for real sensor validation."),
    p("Q8. What are the main limitations?", "Subsection"),
    p("The crop priors may not fit every local soil region. The disease field shift is simulated and the clean-data trade-off is visible. Real field photos and local agronomic review are needed before operational use."),
    p("Q9. How do you run the project locally?", "Subsection"),
    p("Create and activate a Python virtual environment, install requirements-dev.txt, then run python run.py from the repository root. Open http://localhost:8000; API docs are at http://localhost:8000/api/docs."),
    p("Q10. What would you improve next?", "Subsection"),
    p("Collect and review local soil and field-image data, test across phones and districts, calibrate probabilities, and have extension staff review multilingual advisories."),
    Spacer(1, 4 * mm),
    p("8. Quick reference", "Section"),
    table([
        ["Item", "Value"],
        ["Python requirement", "Python 3.11 or newer (see pyproject.toml)."],
        ["Start command", "python run.py"],
        ["App", "http://localhost:8000"],
        ["API docs", "http://localhost:8000/api/docs"],
        ["Model artefacts", "models/crop_model.joblib and models/disease_model.joblib"],
        ["Further project detail", "docs/ARCHITECTURE.md and docs/results.md"],
    ], [45 * mm, 105 * mm]),
    Spacer(1, 4 * mm),
    p("Prepared from the repository's README, backend configuration and routes, training code, architecture note, and measured results report.", "Small"),
]

doc = SimpleDocTemplate(
    OUTPUT,
    pagesize=A4,
    rightMargin=20 * mm,
    leftMargin=20 * mm,
    topMargin=17 * mm,
    bottomMargin=21 * mm,
    title="AgriVed Project Presentation and Viva Guide",
    author="AgriVed project documentation",
    subject="Technologies, architecture, machine-learning methods, results, and viva preparation",
)
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(OUTPUT)
