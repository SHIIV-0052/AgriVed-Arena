/**
 * AgriVed frontend translations (English / Hindi / Tamil).
 *
 * All interface copy lives here so that adding a language means adding one
 * dictionary -- no component changes. Backend payloads already carry
 * `{ en, hi, ta }` objects for agronomic content; use `pick()` for those.
 */

export const LANGUAGES = [
  { code: "en", label: "English", short: "EN" },
  { code: "hi", label: "हिन्दी", short: "हिं" },
  { code: "ta", label: "தமிழ்", short: "த" },
];

export const DEFAULT_LANGUAGE = "en";

const STRINGS = {
  en: {
    nav: { crop: "Crop advisor", disease: "Maize leaf doctor", model: "Model & research" },
    page: {
      crops: "crops",
      inputs: "inputs",
      classes: "classes",
      descriptor: "descriptor dims",
      modes: "pre-processing modes",
      version: "release",
      languages: "languages",
      accuracyNote:
        "Every accuracy figure in this app is measured on held-out data and reported in the model card.",
    },
    brand: { tagline: "Multilingual agricultural decision support" },
    lang: { label: "Interface language" },
    theme: { dark: "Switch to dark theme", light: "Switch to light theme" },
    crop: {
      kicker: "Module 01",
      title: "Crop recommendation",
      subtitle:
        "Enter the soil test and weather readings for your plot. AgriVed ranks the crops that fit that niche and explains which readings drove the decision.",
      formTitle: "Field readings",
      formSubtitle: "Sliders and inputs stay in sync — use whichever is faster.",
      presetLabel: "Start from",
      preset: {
        rice: "Rice belt",
        cotton: "Cotton belt",
        chickpea: "Pulse belt",
        maize: "Maize belt",
      },
      noiseLabel: "Simulated sensor noise",
      noiseHint:
        "Perturbs every reading by this fraction of its population standard deviation before prediction. Watch how the ranking holds up.",
      submit: "Recommend crops",
      reset: "Reset",
      presetApplied: "Preset readings loaded — adjust anything you have real measurements for.",
      emptyTitle: "No recommendation yet",
      emptyBody:
        "Fill the readings and press “Recommend crops”. A verified sample is the fastest way to see the full output.",
      resultTitle: "Recommended crop",
      confidence: "Model confidence",
      matches: "Ranked matches",
      why: "Why this crop?",
      whyHint: "Largest deviations from the typical window of the recommended crop.",
      advisories: "Agronomic advisories",
      advisoriesEmpty: "No soil or climate flags for these readings.",
      profile: "Typical window for this crop",
      profileHint: "Mean ± standard deviation across the training samples of this crop.",
      diagnostics: "Signal diagnostics",
      noiseApplied: "Noise applied",
      ood: "Out of distribution",
      yes: "Yes",
      no: "No",
      modelNote: "Accuracy at this noise level",
      relative: "Relative deviation",
    },
    disease: {
      kicker: "Module 02",
      title: "Maize leaf doctor",
      subtitle:
        "Upload one leaf photo. AgriVed classifies common rust, gray leaf spot, northern leaf blight or healthy tissue, and shows how the same photo scores with and without domain normalisation.",
      uploadTitle: "Drop a leaf photo",
      uploadHint: "JPEG, PNG or WebP · up to 8 MB · one leaf filling the frame works best",
      samplesTitle: "Or try a demo leaf",
      modeLabel: "Pre-processing",
      modeNormalised: "Domain-normalised",
      modeRaw: "Raw capture",
      modeHint:
        "Domain normalisation applies gray-world white balance, CLAHE contrast and reference colour matching before classification.",
      submit: "Diagnose leaf",
      emptyTitle: "No photo analysed yet",
      emptyBody:
        "Drop a leaf photo or pick a demo image to see the class scores, severity estimate and cross-domain comparison.",
      resultTitle: "Diagnosis",
      classScores: "Class scores",
      severity: "Severity estimate",
      severityHint: "Combines the class prior with the lesion load measured in the image.",
      leafStats: "Image measurements",
      symptoms: "Symptoms to confirm in the field",
      management: "Management",
      crossDomain: "Cross-domain check",
      crossDomainHint: "Same photo, two pre-processing regimes.",
      benchmark: "Measured on held-out data",
      fieldShiftAcc: "Field-shift accuracy",
      modelNote: "Classifier",
      lesionRatio: "Lesion load",
      leafRatio: "Leaf area",
      chlorosis: "Chlorosis index",
      sentiment: "Saturation",
      hintFoliage: "foliage pixels",
      hintNonGreen: "non-green tissue",
      hintGreenness: "1 − greenness",
      hintSaturation: "HSV saturation",
    },
    model: {
      kicker: "Module 03",
      title: "Model card & experiments",
      subtitle:
        "The numbers behind the two modules: what was trained, how badly the baselines degrade, and where the limits are.",
      headline: "Headline results",
      cropTable: "Crop recommendation under probe noise",
      cropTableNote: "Accuracy on the 550-sample held-out split, averaged over 5 noise draws.",
      diseaseTable: "Maize classification under domain shift",
      diseaseTableNote:
        "Accuracy of each training strategy on held-out images. The bold column pair is what AgriVed serves.",
      confusion: "Confusion matrix — AgriVed, clean test data",
      dataset: "Datasets",
      protocol: "Protocol",
      limitations: "Limitations",
      cleanAcc: "Clean accuracy",
      fieldShift: "Field-shift accuracy",
      meanShift: "Mean accuracy under shift",
      baseline: "Clean baseline",
      robust: "Noise-robust only",
      proposed: "AgriVed (proposed)",
      samples: "samples",
      classes: "classes",
      loading: "Loading model card…",
    },
    common: {
      confidence: "Confidence",
      loading: "Working…",
      errorTitle: "Something went wrong",
      retry: "Retry",
      close: "Close",
      analyse: "Analyse",
      analyseSample: "Analysing sample…",
      accuracy: "Accuracy",
      model: "Model",
      trained: "Trained",
      trainSize: "Training samples",
      none: "None",
      readMore: "Details",
      language: "Language",
      of: "of",
    },
    footer: {
      aboutTitle: "About AgriVed",
      about:
        "A research prototype for a multilingual agricultural decision-support architecture: noise-robust crop recommendation plus cross-domain maize disease classification, served from a single Python stack.",
      stackTitle: "Stack",
      stack: "FastAPI · scikit-learn · scikit-image · vanilla ES modules · no external CDNs",
      disclaimerTitle: "Important",
      disclaimer:
        "AgriVed is decision support, not a substitute for a soil test, an extension officer or the pesticide label. Always confirm dosages locally.",
    },
  },

  hi: {
    nav: { crop: "फसल सलाह", disease: "मक्का पत्ती जाँच", model: "मॉडल और शोध" },
    page: {
      crops: "फसलें",
      inputs: "इनपुट",
      classes: "वर्ग",
      descriptor: "डिस्क्रिप्टर आयाम",
      modes: "प्री-प्रोसेसिंग मोड",
      version: "रिलीज़",
      languages: "भाषाएँ",
      accuracyNote:
        "इस ऐप में दिखाया गया हर सटीकता आंकड़ा अलग रखे गए परीक्षण डेटा पर मापा गया है और मॉडल कार्ड में दिया गया है।",
    },
    brand: { tagline: "बहुभाषी कृषि निर्णय सहायता" },
    lang: { label: "इंटरफ़ेस भाषा" },
    crop: {
      kicker: "मॉड्यूल 01",
      title: "फसल सिफारिश",
      subtitle:
        "अपने खेत की मिट्टी जाँच और मौसम के आंकड़े भरें। AgriVed उपयुक्त फसलों की सूची बनाता है और बताता है कि किन आंकड़ों ने निर्णय तय किया।",
      formTitle: "खेत के आंकड़े",
      formSubtitle: "स्लाइडर और इनपुट साथ चलते हैं — जो आसान लगे वही उपयोग करें।",
      presetLabel: "शुरुआत करें",
      preset: { rice: "धान क्षेत्र", cotton: "कपास क्षेत्र", chickpea: "दलहन क्षेत्र", maize: "मक्का क्षेत्र" },
      noiseLabel: "सेंसर शोर (सिम्युलेटेड)",
      noiseHint:
        "पूर्वानुमान से पहले हर आंकड़े में उसके मानक विचलन का यह अनुपात जोड़ा जाता है। देखें कि रैंकिंग कैसे टिकती है।",
      submit: "फसल सुझाएँ",
      reset: "रीसेट",
      presetApplied: "नमूना आंकड़े भर दिए गए — जिन मानों की वास्तविक जाँच है उन्हें बदल लें।",
      emptyTitle: "अभी कोई सिफारिश नहीं",
      emptyBody: "आंकड़े भरें और “फसल सुझाएँ” दबाएँ। पूरा परिणाम देखने के लिए नमूना भरना सबसे तेज़ तरीका है।",
      resultTitle: "सुझाई गई फसल",
      confidence: "मॉडल भरोसा",
      matches: "रैंक क्रम",
      why: "यह फसल क्यों?",
      whyHint: "सुझाई गई फसल के सामान्य दायरे से सबसे बड़े अंतर।",
      advisories: "कृषि सलाह",
      advisoriesEmpty: "इन आंकड़ों के लिए कोई चेतावनी नहीं।",
      profile: "इस फसल का सामान्य दायरा",
      profileHint: "इस फसल के प्रशिक्षण नमूनों का औसत ± मानक विचलन।",
      diagnostics: "सिग्नल जाँच",
      noiseApplied: "लागू शोर",
      ood: "सामान्य सीमा से बाहर",
      yes: "हाँ",
      no: "नहीं",
      modelNote: "इस शोर स्तर पर सटीकता",
      relative: "सापेक्ष अंतर",
    },
    disease: {
      kicker: "मॉड्यूल 02",
      title: "मक्का पत्ती जाँच",
      subtitle:
        "एक पत्ती की फोटो अपलोड करें। AgriVed सामान्य रतुआ, भूरा पत्ती धब्बा, उत्तरी पत्ती झुलसा या स्वस्थ पत्ती बताता है और दिखाता है कि वही फोटो डोमेन नॉर्मलाइज़ेशन के साथ और बिना कैसे अंक पाती है।",
      uploadTitle: "पत्ती की फोटो डालें",
      uploadHint: "JPEG, PNG या WebP · 8 MB तक · एक पत्ती फ्रेम में भरना सर्वोत्तम है",
      samplesTitle: "या नमूना पत्ती आज़माएँ",
      modeLabel: "प्री-प्रोसेसिंग",
      modeNormalised: "डोमेन-नॉर्मलाइज़्ड",
      modeRaw: "कच्ची फोटो",
      modeHint: "डोमेन नॉर्मलाइज़ेशन में ग्रे-वर्ल्ड व्हाइट बैलेंस, CLAHE कंट्रास्ट और संदर्भ रंग मिलान लागू होता है।",
      submit: "पत्ती की जाँच करें",
      emptyTitle: "अभी कोई फोटो जाँची नहीं",
      emptyBody: "पत्ती की फोटो डालें या नमूना चुनें और वर्ग स्कोर, गंभीरता अनुमान और क्रॉस-डोमेन तुलना देखें।",
      resultTitle: "निदान",
      classScores: "वर्ग स्कोर",
      severity: "गंभीरता अनुमान",
      severityHint: "रोग वर्ग के साथ फोटो में मापे गए धब्बों का संयोजन।",
      leafStats: "फोटो मापन",
      symptoms: "खेत में पुष्टि करने योग्य लक्षण",
      management: "प्रबंधन",
      crossDomain: "क्रॉस-डोमेन जाँच",
      crossDomainHint: "एक ही फोटो, दो प्री-प्रोसेसिंग तरीके।",
      benchmark: "अलग रखे डेटा पर मापा गया",
      fieldShiftAcc: "फील्ड-शिफ्ट सटीकता",
      modelNote: "क्लासिफायर",
      lesionRatio: "धब्बों का भार",
      leafRatio: "पत्ती क्षेत्र",
      chlorosis: "क्लोरोसिस सूचकांक",
      sentiment: "संतृप्ति",
      hintFoliage: "हरे पत्ती पिक्सेल",
      hintNonGreen: "गैर-हरा ऊतक",
      hintGreenness: "1 − हरापन",
      hintSaturation: "HSV संतृप्ति",
    },
    model: {
      kicker: "मॉड्यूल 03",
      title: "मॉडल कार्ड और प्रयोग",
      subtitle: "दोनों मॉड्यूल के आंकड़े: क्या प्रशिक्षित हुआ, बेसलाइन कितनी गिरती है और सीमाएँ क्या हैं।",
      headline: "मुख्य परिणाम",
      cropTable: "सेंसर शोर में फसल सिफारिश",
      cropTableNote: "550 नमूनों के परीक्षण सेट पर सटीकता, 5 शोर दोहराव का औसत।",
      diseaseTable: "डोमेन शिफ्ट में मक्का वर्गीकरण",
      diseaseTableNote: "हर प्रशिक्षण रणनीति की सटीकता। मोटा कॉलम युग्म वही है जो AgriVed देता है।",
      confusion: "कन्फ्यूजन मैट्रिक्स — AgriVed, स्वच्छ परीक्षण डेटा",
      dataset: "डेटासेट",
      protocol: "प्रोटोकॉल",
      limitations: "सीमाएँ",
      cleanAcc: "स्वच्छ सटीकता",
      fieldShift: "फील्ड-शिफ्ट सटीकता",
      meanShift: "शिफ्ट में औसत सटीकता",
      baseline: "स्वच्छ बेसलाइन",
      robust: "केवल शोर-रोधी",
      proposed: "AgriVed (प्रस्तावित)",
      samples: "नमूने",
      classes: "वर्ग",
      loading: "मॉडल कार्ड लोड हो रहा है…",
    },
    common: {
      confidence: "भरोसा",
      loading: "काम चल रहा है…",
      errorTitle: "कुछ गड़बड़ हुई",
      retry: "फिर कोशिश करें",
      close: "बंद करें",
      analyse: "जाँचें",
      analyseSample: "नमूना जाँचा जा रहा है…",
      accuracy: "सटीकता",
      model: "मॉडल",
      trained: "प्रशिक्षित",
      trainSize: "प्रशिक्षण नमूने",
      none: "कोई नहीं",
      readMore: "विवरण",
      language: "भाषा",
      of: "में से",
    },
    theme: { dark: "à¤¡à¤¾à¤°à¥à¤• à¤¥à¥€à¤® à¤šà¤¾à¤²à¥‚ à¤•à¤°à¥‡à¤‚", light: "à¤²à¤¾à¤‡à¤Ÿ à¤¥à¥€à¤® à¤šà¤¾à¤²à¥‚ à¤•à¤°à¥‡à¤‚" },
    footer: {
      aboutTitle: "AgriVed के बारे में",
      about:
        "बहुभाषी कृषि निर्णय-सहायता संरचना का शोध प्रोटोटाइप: शोर-रोधी फसल सिफारिश और क्रॉस-डोमेन मक्का रोग वर्गीकरण, एक ही Python स्टैक से।",
      stackTitle: "टेक्नोलॉजी",
      stack: "FastAPI · scikit-learn · scikit-image · शुद्ध ES मॉड्यूल · कोई बाहरी CDN नहीं",
      disclaimerTitle: "महत्वपूर्ण",
      disclaimer:
        "AgriVed निर्णय सहायता है, मिट्टी जाँच, कृषि अधिकारी या कीटनाशक लेबल का विकल्प नहीं। खुराक की पुष्टि स्थानीय स्तर पर करें।",
    },
  },

  ta: {
    nav: { crop: "பயிர் ஆலோசனை", disease: "மக்காச்சோள இலை மருத்துவர்", model: "மாதிரி & ஆய்வு" },
    page: {
      crops: "பயிர்கள்",
      inputs: "உள்ளீடுகள்",
      classes: "வகைகள்",
      descriptor: "விவரிப்பு அளவுகள்",
      modes: "முன் செயலாக்க முறைகள்",
      version: "வெளியீடு",
      languages: "மொழிகள்",
      accuracyNote:
        "இந்த செயலியில் உள்ள ஒவ்வொரு துல்லியமும் தனியாக வைக்கப்பட்ட தரவில் அளவிடப்பட்டு மாதிரி அறிக்கையில் வழங்கப்படுகிறது.",
    },
    brand: { tagline: "பல மொழி வேளாண் முடிவு ஆதரவு" },
    lang: { label: "இடைமுக மொழி" },
    crop: {
      kicker: "தொகுதி 01",
      title: "பயிர் பரிந்துரை",
      subtitle:
        "உங்கள் நிலத்தின் மண் பரிசோதனை மற்றும் வானிலை அளவீடுகளை உள்ளிடவும். AgriVed பொருத்தமான பயிர்களைத் தரவரிசைப்படுத்தி, எந்த அளவீடுகள் முடிவை தீர்மானித்தன என்பதையும் விளக்குகிறது.",
      formTitle: "வயல் அளவீடுகள்",
      formSubtitle: "ஸ்லைடரும் உள்ளீடும் ஒன்றாக இயங்கும் — எது எளிதோ அதைப் பயன்படுத்தவும்.",
      presetLabel: "இதிலிருந்து தொடங்கு",
      preset: {
        rice: "நெல் பட்டை",
        cotton: "பருத்தி பட்டை",
        chickpea: "பருப்பு பட்டை",
        maize: "மக்காச்சோள பட்டை",
      },
      noiseLabel: "உணரி இரைச்சல் (உருவகப்படுத்தல்)",
      noiseHint:
        "கணிப்புக்கு முன் ஒவ்வொரு அளவீட்டிலும் அதன் நிலையான விலகலின் இந்த விகிதம் சேர்க்கப்படும். தரவரிசை எப்படி நிலைத்திருக்கிறது என்பதைப் பாருங்கள்.",
      submit: "பயிர்களைப் பரிந்துரை செய்",
      reset: "மீட்டமை",
      presetApplied: "மாதிரி அளவீடுகள் நிரப்பப்பட்டன — உண்மையான அளவீடுகள் இருந்தால் மாற்றவும்.",
      emptyTitle: "இன்னும் பரிந்துரை இல்லை",
      emptyBody:
        "அளவீடுகளை நிரப்பி “பயிர்களைப் பரிந்துரை செய்” அழுத்தவும். முழு முடிவை விரைவாகக் காண மாதிரி மதிப்புகளைப் பயன்படுத்தவும்.",
      resultTitle: "பரிந்துரைக்கப்பட்ட பயிர்",
      confidence: "மாதிரி நம்பகத்தன்மை",
      matches: "தரவரிசை",
      why: "இந்தப் பயிர் ஏன்?",
      whyHint: "பரிந்துரைக்கப்பட்ட பயிரின் வழக்கமான வரம்பிலிருந்து மிகப்பெரிய வேறுபாடுகள்.",
      advisories: "வேளாண் ஆலோசனைகள்",
      advisoriesEmpty: "இந்த அளவீடுகளுக்கு எந்த எச்சரிக்கையும் இல்லை.",
      profile: "இந்தப் பயிரின் வழக்கமான வரம்பு",
      profileHint: "இந்தப் பயிரின் பயிற்சி மாதிரிகளின் சராசரி ± நிலையான விலகல்.",
      diagnostics: "சமிக்ஞை பரிசோதனை",
      noiseApplied: "பயன்படுத்திய இரைச்சல்",
      ood: "வழக்கமான வரம்பிற்கு வெளியே",
      yes: "ஆம்",
      no: "இல்லை",
      modelNote: "இந்த இரைச்சல் நிலையில் துல்லியம்",
      relative: "ஒப்பு வேறுபாடு",
    },
    disease: {
      kicker: "தொகுதி 02",
      title: "மக்காச்சோள இலை மருத்துவர்",
      subtitle:
        "ஒரு இலையின் புகைப்படத்தைப் பதிவேற்றவும். AgriVed பொது துரு, சாம்பல் இலைப்புள்ளி, வடக்கு இலைக் கருகல் அல்லது ஆரோக்கியமான திசுவை வகைப்படுத்தி, கள-இயல்பாக்கத்துடன் மற்றும் இல்லாமல் அதே படம் எப்படி மதிப்பிடப்படுகிறது என்பதைக் காட்டுகிறது.",
      uploadTitle: "இலை புகைப்படத்தை இடவும்",
      uploadHint: "JPEG, PNG அல்லது WebP · 8 MB வரை · ஒரு இலை முழு படத்திலும் இருந்தால் சிறந்தது",
      samplesTitle: "அல்லது மாதிரி இலையை முயற்சிக்கவும்",
      modeLabel: "முன் செயலாக்கம்",
      modeNormalised: "கள-இயல்பாக்கம்",
      modeRaw: "மூலப் படம்",
      modeHint:
        "கள-இயல்பாக்கத்தில் சாம்பல்-உலக வெள்ளை சமநிலை, CLAHE மாறுபாடு மற்றும் குறிப்பு நிறப் பொருத்தம் பயன்படுத்தப்படும்.",
      submit: "இலையைப் பரிசோதி",
      emptyTitle: "இன்னும் படம் பரிசோதிக்கப்படவில்லை",
      emptyBody:
        "இலைப் புகைப்படத்தை இடவும் அல்லது மாதிரிப் படத்தைத் தேர்ந்தெடுத்து வகை மதிப்பெண்கள், தீவிரத்தன்மை மதிப்பீடு மற்றும் கள ஒப்பீட்டைப் பார்க்கவும்.",
      resultTitle: "கண்டறிதல்",
      classScores: "வகை மதிப்பெண்கள்",
      severity: "தீவிரத்தன்மை மதிப்பீடு",
      severityHint: "நோய் வகையுடன் படத்தில் அளந்த புள்ளிகளின் அளவை இணைக்கிறது.",
      leafStats: "பட அளவீடுகள்",
      symptoms: "வயலில் உறுதிப்படுத்த வேண்டிய அறிகுறிகள்",
      management: "பராமரிப்பு",
      crossDomain: "கள ஒப்பீடு",
      crossDomainHint: "ஒரே படம், இரண்டு முன் செயலாக்க முறைகள்.",
      benchmark: "தனியாக வைத்த தரவில் அளவிடப்பட்டது",
      fieldShiftAcc: "கள மாற்றத் துல்லியம்",
      modelNote: "வகைப்படுத்தி",
      lesionRatio: "புள்ளிப் பளு",
      leafRatio: "இலைப்பரப்பு",
      chlorosis: "பச்சையம் குறைவு குறியீடு",
      sentiment: "நிறைவு",
      hintFoliage: "பச்சை இலை பிக்சல்கள்",
      hintNonGreen: "பச்சை அல்லாத திசு",
      hintGreenness: "1 − பசுமை",
      hintSaturation: "HSV நிறைவு",
    },
    model: {
      kicker: "தொகுதி 03",
      title: "மாதிரி அறிக்கை & சோதனைகள்",
      subtitle:
        "இரு தொகுதிகளின் பின்னணி எண்கள்: என்ன பயிற்றுவிக்கப்பட்டது, அடிப்படை மாதிரிகள் எவ்வளவு தளர்கின்றன, வரம்புகள் என்ன.",
      headline: "முக்கிய முடிவுகள்",
      cropTable: "உணரி இரைச்சலில் பயிர் பரிந்துரை",
      cropTableNote: "550 மாதிரிகளைக் கொண்ட தனித் தரவில் துல்லியம், 5 இரைச்சல் மறுநிகழ்வுகளின் சராசரி.",
      diseaseTable: "கள மாற்றத்தில் மக்காச்சோள வகைப்படுத்தல்",
      diseaseTableNote: "ஒவ்வொரு பயிற்சி அணுகுமுறையின் துல்லியம். தடிமனான நிரல் இணை AgriVed வழங்குவது.",
      confusion: "குழப்ப அட்டவணை — AgriVed, தூய சோதனைத் தரவு",
      dataset: "தரவுத்தொகுப்புகள்",
      protocol: "நடைமுறை",
      limitations: "வரம்புகள்",
      cleanAcc: "தூய துல்லியம்",
      fieldShift: "கள மாற்றத் துல்லியம்",
      meanShift: "மாற்றத்தில் சராசரி துல்லியம்",
      baseline: "தூய அடிப்படை",
      robust: "இரைச்சல்-எதிர்ப்பு மட்டும்",
      proposed: "AgriVed (பரிந்துரைக்கப்பட்டது)",
      samples: "மாதிரிகள்",
      classes: "வகைகள்",
      loading: "மாதிரி அறிக்கை ஏற்றப்படுகிறது…",
    },
    common: {
      confidence: "நம்பகத்தன்மை",
      loading: "வேலை நடக்கிறது…",
      errorTitle: "ஏதோ தவறு நடந்தது",
      retry: "மீண்டும் முயற்சி",
      close: "மூடு",
      analyse: "பரிசோதி",
      analyseSample: "மாதிரி பரிசோதிக்கப்படுகிறது…",
      accuracy: "துல்லியம்",
      model: "மாதிரி",
      trained: "பயிற்றுவிக்கப்பட்டது",
      trainSize: "பயிற்சி மாதிரிகள்",
      none: "எதுவுமில்லை",
      readMore: "விவரங்கள்",
      language: "மொழி",
      of: "இல்",
    },
    theme: { dark: "இருண்ட தோற்றத்துக்கு மாறவும்", light: "வெளிர் தோற்றத்துக்கு மாறவும்" },
    footer: {
      aboutTitle: "AgriVed பற்றி",
      about:
        "பல மொழி வேளாண் முடிவு ஆதரவு கட்டமைப்பின் ஆய்வு முன்மாதிரி: இரைச்சல்-எதிர்ப்பு பயிர் பரிந்துரை மற்றும் குறுக்கு-களம் மக்காச்சோள நோய் வகைப்படுத்தல், ஒரே Python அடுக்கில்.",
      stackTitle: "தொழில்நுட்பம்",
      stack: "FastAPI · scikit-learn · scikit-image · தூய ES தொகுதிகள் · வெளி CDN இல்லை",
      disclaimerTitle: "முக்கியம்",
      disclaimer:
        "AgriVed முடிவு ஆதரவு மட்டுமே; மண் பரிசோதனை, வேளாண் அதிகாரி அல்லது பூச்சிக்கொல்லி லேபிளுக்கு மாற்று அல்ல. அளவுகளை உள்ளூரில் உறுதிப்படுத்தவும்.",
    },
  },
};

/** Resolve a dotted key path inside a dictionary. */
function resolve(dictionary, path) {
  return path
    .split(".")
    .reduce((node, part) => (node == null ? undefined : node[part]), dictionary);
}

/**
 * Translate a dotted key for a language, falling back to English and finally to
 * the key itself so a missing string is visible in development.
 */
export function t(lang, path) {
  return (
    resolve(STRINGS[lang] ?? STRINGS[DEFAULT_LANGUAGE], path) ??
    resolve(STRINGS[DEFAULT_LANGUAGE], path) ??
    path
  );
}

/** Pick the best available translation from a `{en, hi, ta}` payload object. */
export function pick(value, lang) {
  if (value == null) return "";
  if (typeof value === "string") return value;
  return value[lang] ?? value[DEFAULT_LANGUAGE] ?? Object.values(value)[0] ?? "";
}

/** Format a number the same way in every language (latin digits stay readable). */
export function pct(value, digits = 1) {
  if (value == null || Number.isNaN(Number(value))) return "—";
  return `${(Number(value) * 100).toFixed(digits)}%`;
}

/** Compact number formatting for counts and physical units. */
export function num(value, digits = 1) {
  if (value == null || Number.isNaN(Number(value))) return "—";
  const number = Number(value);
  return Number.isInteger(number) ? String(number) : number.toFixed(digits);
}

/**
 * Apply translations to every element carrying a `data-i18n*` attribute.
 * Called on boot and again whenever the language changes.
 */
export function applyStaticTranslations(root, lang) {
  root.querySelectorAll("[data-i18n]").forEach((node) => {
    node.textContent = t(lang, node.dataset.i18n);
  });
  root.querySelectorAll("[data-i18n-placeholder]").forEach((node) => {
    node.setAttribute("placeholder", t(lang, node.dataset.i18nPlaceholder));
  });
  root.querySelectorAll("[data-i18n-aria-label]").forEach((node) => {
    node.setAttribute("aria-label", t(lang, node.dataset.i18nAriaLabel));
  });
  root.querySelectorAll("[data-i18n-title]").forEach((node) => {
    node.setAttribute("title", t(lang, node.dataset.i18nTitle));
  });
  if (root.documentElement) {
    root.documentElement.setAttribute("lang", lang);
  }
}
