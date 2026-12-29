"""Multilingual agronomic knowledge base.

Every user-facing string produced by the backend is stored here as a
``{language: text}`` mapping, so the API always returns all supported
languages at once. The frontend can then switch language instantly, without a
network round-trip, and report writers can quote the exact wording used by the
app.

Supported languages: English (``en``), Hindi (``hi``), Tamil (``ta``).
Translations are written for readability by practising farmers; they should
still be validated by the local Krishi Vigyan Kendra before large-scale rollout.
"""

from __future__ import annotations

from typing import Callable

LANGUAGES = ("en", "hi", "ta")

# ---------------------------------------------------------------------------
# Taxonomy labels
# ---------------------------------------------------------------------------
FAMILY_LABELS: dict[str, dict[str, str]] = {
    "cereal": {"en": "Cereal", "hi": "अनाज", "ta": "தானியம்"},
    "pulse": {"en": "Pulse", "hi": "दलहन", "ta": "பருப்பு வகை"},
    "fruit": {"en": "Fruit", "hi": "फल", "ta": "பழம்"},
    "plantation": {"en": "Plantation crop", "hi": "बागान फसल", "ta": "தோட்டப் பயிர்"},
    "fibre": {"en": "Fibre crop", "hi": "रेशे वाली फसल", "ta": "நார்ப் பயிர்"},
}

SEASON_LABELS: dict[str, dict[str, str]] = {
    "kharif": {"en": "Kharif (monsoon)", "hi": "खरीफ (मानसून)", "ta": "காரிஃப் (பருவமழை)"},
    "rabi": {"en": "Rabi (winter)", "hi": "रबी (शीतकाल)", "ta": "ரபி (குளிர்காலம்)"},
    "zaid": {"en": "Zaid (summer)", "hi": "जायद (ग्रीष्म)", "ta": "ஜாயித் (கோடை)"},
    "annual": {"en": "Annual", "hi": "वार्षिक", "ta": "ஆண்டுப் பயிர்"},
    "perennial": {"en": "Perennial / orchard", "hi": "बहुवर्षीय / बाग", "ta": "பல ஆண்டுப் பயிர்"},
}

# ---------------------------------------------------------------------------
# Crop catalogue (22 classes of the recommendation model)
# ---------------------------------------------------------------------------
CROP_INFO: dict[str, dict[str, object]] = {
    "rice": {
        "names": {"en": "Rice", "hi": "धान", "ta": "நெல்"},
        "scientific": "Oryza sativa",
        "family": "cereal",
        "season": "kharif",
    },
    "maize": {
        "names": {"en": "Maize", "hi": "मक्का", "ta": "மக்காச்சோளம்"},
        "scientific": "Zea mays",
        "family": "cereal",
        "season": "kharif",
    },
    "chickpea": {
        "names": {"en": "Chickpea", "hi": "चना", "ta": "கொண்டைக்கடலை"},
        "scientific": "Cicer arietinum",
        "family": "pulse",
        "season": "rabi",
    },
    "kidneybeans": {
        "names": {"en": "Kidney beans", "hi": "राजमा", "ta": "ராஜ்மா"},
        "scientific": "Phaseolus vulgaris",
        "family": "pulse",
        "season": "kharif",
    },
    "pigeonpeas": {
        "names": {"en": "Pigeon peas", "hi": "अरहर", "ta": "துவரை"},
        "scientific": "Cajanus cajan",
        "family": "pulse",
        "season": "kharif",
    },
    "mothbeans": {
        "names": {"en": "Moth beans", "hi": "मोठ", "ta": "பயறு (மோத்)"},
        "scientific": "Vigna aconitifolia",
        "family": "pulse",
        "season": "kharif",
    },
    "mungbean": {
        "names": {"en": "Mung bean", "hi": "मूंग", "ta": "பச்சைப்பயறு"},
        "scientific": "Vigna radiata",
        "family": "pulse",
        "season": "kharif",
    },
    "blackgram": {
        "names": {"en": "Black gram", "hi": "उड़द", "ta": "உளுந்து"},
        "scientific": "Vigna mungo",
        "family": "pulse",
        "season": "kharif",
    },
    "lentil": {
        "names": {"en": "Lentil", "hi": "मसूर", "ta": "மசூர்"},
        "scientific": "Lens culinaris",
        "family": "pulse",
        "season": "rabi",
    },
    "pomegranate": {
        "names": {"en": "Pomegranate", "hi": "अनार", "ta": "மாதுளை"},
        "scientific": "Punica granatum",
        "family": "fruit",
        "season": "perennial",
    },
    "banana": {
        "names": {"en": "Banana", "hi": "केला", "ta": "வாழை"},
        "scientific": "Musa paradisiaca",
        "family": "fruit",
        "season": "annual",
    },
    "mango": {
        "names": {"en": "Mango", "hi": "आम", "ta": "மாம்பழம்"},
        "scientific": "Mangifera indica",
        "family": "fruit",
        "season": "perennial",
    },
    "grapes": {
        "names": {"en": "Grapes", "hi": "अंगूर", "ta": "திராட்சை"},
        "scientific": "Vitis vinifera",
        "family": "fruit",
        "season": "perennial",
    },
    "watermelon": {
        "names": {"en": "Watermelon", "hi": "तरबूज", "ta": "தர்பூசணி"},
        "scientific": "Citrullus lanatus",
        "family": "fruit",
        "season": "zaid",
    },
    "muskmelon": {
        "names": {"en": "Muskmelon", "hi": "खरबूजा", "ta": "முலாம்பழம்"},
        "scientific": "Cucumis melo",
        "family": "fruit",
        "season": "zaid",
    },
    "apple": {
        "names": {"en": "Apple", "hi": "सेब", "ta": "ஆப்பிள்"},
        "scientific": "Malus domestica",
        "family": "fruit",
        "season": "perennial",
    },
    "orange": {
        "names": {"en": "Orange", "hi": "संतरा", "ta": "ஆரஞ்சு"},
        "scientific": "Citrus sinensis",
        "family": "fruit",
        "season": "perennial",
    },
    "papaya": {
        "names": {"en": "Papaya", "hi": "पपीता", "ta": "பப்பாளி"},
        "scientific": "Carica papaya",
        "family": "fruit",
        "season": "annual",
    },
    "coconut": {
        "names": {"en": "Coconut", "hi": "नारियल", "ta": "தேங்காய்"},
        "scientific": "Cocos nucifera",
        "family": "plantation",
        "season": "perennial",
    },
    "cotton": {
        "names": {"en": "Cotton", "hi": "कपास", "ta": "பருத்தி"},
        "scientific": "Gossypium hirsutum",
        "family": "fibre",
        "season": "kharif",
    },
    "jute": {
        "names": {"en": "Jute", "hi": "जूट", "ta": "சணல்"},
        "scientific": "Corchorus olitorius",
        "family": "fibre",
        "season": "kharif",
    },
    "coffee": {
        "names": {"en": "Coffee", "hi": "कॉफी", "ta": "காபி"},
        "scientific": "Coffea arabica",
        "family": "plantation",
        "season": "perennial",
    },
}

# ---------------------------------------------------------------------------
# Maize disease catalogue (4 classes of the classifier)
# ---------------------------------------------------------------------------
DISEASE_INFO: dict[str, dict[str, object]] = {
    "common_rust": {
        "names": {"en": "Common rust", "hi": "सामान्य रतुआ", "ta": "பொது துரு நோய்"},
        "pathogen": "Puccinia sorghi",
        "severity_weight": 0.55,
        "symptoms": {
            "en": (
                "Small cinnamon-brown pustules scattered over both leaf surfaces. "
                "The pustules rupture and release powdery rust spores, and cool humid "
                "nights accelerate spread."
            ),
            "hi": (
                "पत्ती की दोनों सतहों पर छोटे भूरे-लाल फुंसीनुमा धब्बे। फुंसियाँ फटकर पाउडर "
                "जैसे बीजाणु छोड़ती हैं और ठंडी नम रातों में रोग तेजी से फैलता है।"
            ),
            "ta": (
                "இலையின் இரு பக்கங்களிலும் சிறிய பழுப்பு-சிவப்பு கொப்புளங்கள். அவை வெடித்து "
                "தூள் போன்ற வித்துக்களை வெளியிடும்; குளிர்ந்த ஈரமான இரவுகளில் வேகமாகப் பரவும்."
            ),
        },
        "management": {
            "en": (
                "Sow rust-resistant hybrids, remove volunteer maize plants, and spray "
                "propiconazole 25% EC (1 ml/litre) or mancozeb 75% WP (2.5 g/litre) at the "
                "first pustules. Repeat after 15 days only if new pustules appear."
            ),
            "hi": (
                "रतुआ-रोधी संकर किस्में बोएँ, स्वयं उगे मक्का पौधे हटाएँ और पहली फुंसी दिखते ही "
                "प्रोपिकोनाज़ोल 25% EC (1 मिली/लीटर) या मैंकोज़ेब 75% WP (2.5 ग्राम/लीटर) का "
                "छिड़काव करें। नई फुंसियाँ दिखने पर ही 15 दिन बाद दोहराएँ।"
            ),
            "ta": (
                "துரு நோய் எதிர்ப்பு கலப்பினங்களை நடவும், தானாக வளர்ந்த மக்காச்சோளச் செடிகளை "
                "அகற்றவும், முதல் கொப்புளம் தெரிந்தவுடன் ப்ரோபிகோனசோல் 25% EC "
                "(1 மி.லி/லிட்டர்) அல்லது மேங்கோசெப் 75% WP (2.5 கிராம்/லிட்டர்) தெளிக்கவும். "
                "புதிய கொப்புளங்கள் தோன்றினால் மட்டும் 15 நாட்களுக்குப் பின் மீண்டும் தெளிக்கவும்."
            ),
        },
    },
    "gray_leaf_spot": {
        "names": {"en": "Gray leaf spot", "hi": "भूरा पत्ती धब्बा", "ta": "சாம்பல் இலைப்புள்ளி"},
        "pathogen": "Cercospora zeae-maydis",
        "severity_weight": 0.60,
        "symptoms": {
            "en": (
                "Rectangular tan to grey lesions that run parallel to the leaf veins, "
                "usually with a narrow yellow halo. Lesions merge in humid weather and "
                "can blight the whole leaf."
            ),
            "hi": (
                "पत्ती की नसों के समानांतर आयताकार भूरे-स्लेटी धब्बे, जिनके चारों ओर पीला घेरा "
                "होता है। नम मौसम में धब्बे मिलकर पूरी पत्ती झुलसा देते हैं।"
            ),
            "ta": (
                "இலை நரம்புகளுக்கு இணையாக செவ்வக வடிவ பழுப்பு-சாம்பல் புள்ளிகள், சுற்றி மெல்லிய "
                "மஞ்சள் வளையம். ஈரப்பதமான காலநிலையில் புள்ளிகள் இணைந்து முழு இலையும் கருகும்."
            ),
        },
        "management": {
            "en": (
                "Rotate with a non-host crop for one season, bury or remove infected "
                "residue, and spray azoxystrobin 23% SC (1 ml/litre) or propiconazole when "
                "lesions first appear on the lower leaves."
            ),
            "hi": (
                "एक सीजन गैर-परपोषी फसल के साथ फसल चक्र अपनाएँ, संक्रमित अवशेष मिट्टी में दबाएँ "
                "या हटाएँ, और निचली पत्तियों पर धब्बे दिखते ही एज़ोक्सीस्ट्रोबिन 23% SC "
                "(1 मिली/लीटर) या प्रोपिकोनाज़ोल का छिड़काव करें।"
            ),
            "ta": (
                "ஒரு பட்டம் ஏற்றத்தகாத பயிருடன் பயிர்சுழற்சி செய்யவும், பாதிக்கப்பட்ட எச்சங்களை "
                "அழிக்கவும், கீழ் இலைகளில் புள்ளிகள் தோன்றியவுடன் அசாக்சிஸ்ட்ரோபின் 23% SC "
                "(1 மி.லி/லிட்டர்) அல்லது ப்ரோபிகோனசோல் தெளிக்கவும்."
            ),
        },
    },
    "northern_leaf_blight": {
        "names": {
            "en": "Northern leaf blight",
            "hi": "उत्तरी पत्ती झुलसा",
            "ta": "வடக்கு இலைக் கருகல்",
        },
        "pathogen": "Exserohilum turcicum",
        "severity_weight": 0.75,
        "symptoms": {
            "en": (
                "Long cigar-shaped grey-green to tan lesions of 3-15 cm that start on the "
                "lower leaves and move upward. Heavy infection destroys leaf area before "
                "grain filling, cutting yield sharply."
            ),
            "hi": (
                "3-15 सेमी के लंबे सिगार जैसे धूसर-हरे से भूरे धब्बे, जो निचली पत्तियों से शुरू "
                "होकर ऊपर बढ़ते हैं। अधिक संक्रमण में दाना भरने से पहले पत्ती क्षेत्र नष्ट हो जाता है।"
            ),
            "ta": (
                "3-15 செ.மீ நீளமான சுருட்டை வடிவ சாம்பல்-பச்சை முதல் பழுப்பு புள்ளிகள், கீழ் "
                "இலைகளில் தொடங்கி மேலே பரவும். கடுமையான தாக்குதலில் தானியம் நிரம்பும் முன் "
                "இலைப்பரப்பு அழிந்து மகசூல் குறையும்."
            ),
        },
        "management": {
            "en": (
                "Grow blight-resistant hybrids, keep at least one season of crop rotation, "
                "and spray mancozeb 75% WP (2.5 g/litre) or a strobilurin-triazole mixture at "
                "the early lesion stage, repeating after 10-15 days."
            ),
            "hi": (
                "झुलसा-रोधी संकर किस्में लगाएँ, कम से कम एक सीजन फसल चक्र रखें, और शुरुआती "
                "धब्बों पर मैंकोज़ेब 75% WP (2.5 ग्राम/लीटर) या स्ट्रोबिलुरिन-ट्रायज़ोल मिश्रण "
                "छिड़कें तथा 10-15 दिन बाद दोहराएँ।"
            ),
            "ta": (
                "கருகல் நோய் எதிர்ப்பு கலப்பினங்களை நடவும், குறைந்தது ஒரு பட்டம் பயிர்சுழற்சி "
                "செய்யவும், தொடக்க நிலைப் புள்ளிகளில் மேங்கோசெப் 75% WP (2.5 கிராம்/லிட்டர்) "
                "அல்லது ஸ்ட்ரோபிலுரின்-ட்ரையசோல் கலவையைத் தெளித்து 10-15 நாட்களுக்குப் பின் "
                "மீண்டும் தெளிக்கவும்."
            ),
        },
    },
    "healthy": {
        "names": {"en": "Healthy leaf", "hi": "स्वस्थ पत्ती", "ta": "ஆரோக்கியமான இலை"},
        "pathogen": "-",
        "severity_weight": 0.0,
        "symptoms": {
            "en": (
                "Leaf colour is uniform green, with no pustules, streaks or necrotic spots "
                "detected inside the analysed region."
            ),
            "hi": (
                "पत्ती का रंग एकसमान हरा है और विश्लेषित भाग में कोई फुंसी, धारी या मृत धब्बा "
                "नहीं मिला।"
            ),
            "ta": (
                "இலையின் நிறம் சீரான பச்சை; பரிசோதித்த பகுதியில் கொப்புளங்கள், கோடுகள் அல்லது "
                "இறந்த புள்ளிகள் இல்லை."
            ),
        },
        "management": {
            "en": (
                "No treatment required. Continue scouting 10 plants per field every week, keep "
                "the field weed-free, and re-check if humidity stays above 85% for more than "
                "three days."
            ),
            "hi": (
                "किसी उपचार की आवश्यकता नहीं। प्रति खेत 10 पौधों की साप्ताहिक निगरानी रखें, खेत "
                "को खरपतवार मुक्त रखें, और यदि तीन दिन से अधिक आर्द्रता 85% से ऊपर रहे तो फिर जाँचें।"
            ),
            "ta": (
                "சிகிச்சை தேவையில்லை. வயலுக்கு 10 செடிகளை வாரந்தோறும் கண்காணிக்கவும், களை "
                "இல்லாமல் வைக்கவும், மூன்று நாட்களுக்கு மேல் ஈரப்பதம் 85%க்கு மேல் இருந்தால் "
                "மீண்டும் பரிசோதிக்கவும்."
            ),
        },
    },
}

# ---------------------------------------------------------------------------
# Rule-based advisory engine for crop recommendation
# ---------------------------------------------------------------------------
AdvisoryRule = dict[str, object]


def _rule(
    rule_id: str,
    level: str,
    condition: Callable[[dict[str, float]], bool],
    messages: dict[str, str],
) -> AdvisoryRule:
    return {"id": rule_id, "level": level, "condition": condition, "message": messages}


CROP_RULES: list[AdvisoryRule] = [
    _rule(
        "low_nitrogen",
        "warning",
        lambda ctx: ctx["N"] < 60,
        {
            "en": "Nitrogen is low. Add well-rotted farmyard manure or compost and split the urea dose into two applications.",
            "hi": "नाइट्रोजन कम है। सड़ी हुई गोबर खाद या कंपोस्ट डालें और यूरिया की मात्रा दो बार में बाँटकर दें।",
            "ta": "நைட்ரஜன் குறைவாக உள்ளது. நன்கு மக்கிய தொழு உரம் அல்லது உரம்சத்தைச் சேர்த்து, யூரியாவை இரண்டு தவணையாக இடவும்.",
        },
    ),
    _rule(
        "high_nitrogen",
        "caution",
        lambda ctx: ctx["N"] > 180,
        {
            "en": "Nitrogen is well above the usual range. Excess urea causes lodging and attracts sucking pests, so reduce the top dressing.",
            "hi": "नाइट्रोजन सामान्य सीमा से काफी अधिक है। अधिक यूरिया से फसल गिर सकती है और रस चूसने वाले कीट लगते हैं, इसलिए टॉप ड्रेसिंग घटाएँ।",
            "ta": "நைட்ரஜன் வழக்கமான அளவை விட அதிகம். அதிக யூரியா பயிர் சாய்வதற்கும் பூச்சித் தாக்குதலுக்கும் வழிவகுக்கும்; எனவே மேலுரத்தைக் குறைக்கவும்.",
        },
    ),
    _rule(
        "low_phosphorus",
        "warning",
        lambda ctx: ctx["P"] < 25,
        {
            "en": "Phosphorus is low. Apply DAP or single super phosphate as a basal dose at sowing so the roots establish early.",
            "hi": "फॉस्फोरस कम है। बुवाई के समय DAP या सिंगल सुपर फॉस्फेट आधार खुराक के रूप में दें, जिससे जड़ें जल्दी बनें।",
            "ta": "பாஸ்பரஸ் குறைவு. விதைப்பின் போது DAP அல்லது சிங்கிள் சூப்பர் பாஸ்பேட்டை அடியுரமாக இடவும்; வேர்கள் விரைவாக வளரும்.",
        },
    ),
    _rule(
        "low_potassium",
        "warning",
        lambda ctx: ctx["K"] < 40,
        {
            "en": "Potassium is low. A basal dose of muriate of potash improves stem strength and disease tolerance.",
            "hi": "पोटैशियम कम है। म्यूरेट ऑफ पोटाश की आधार खुराक तने की मजबूती और रोग सहनशीलता बढ़ाती है।",
            "ta": "பொட்டாசியம் குறைவு. மியூரியேட் ஆஃப் பொட்டாஷ் அடியுரம் தண்டு வலிமையையும் நோய் எதிர்ப்பையும் அதிகரிக்கும்.",
        },
    ),
    _rule(
        "acidic_soil",
        "warning",
        lambda ctx: ctx["ph"] < 5.5,
        {
            "en": "Soil is acidic (pH below 5.5). Apply agricultural lime 2-4 weeks before sowing and re-test pH after harvest.",
            "hi": "मिट्टी अम्लीय है (pH 5.5 से कम)। बुवाई से 2-4 सप्ताह पहले कृषि चूना डालें और कटाई के बाद pH दोबारा जाँचें।",
            "ta": "மண் அமிலத்தன்மை கொண்டது (pH 5.5க்குக் கீழ்). விதைப்பதற்கு 2-4 வாரங்களுக்கு முன் விவசாய சுண்ணாம்பு இடவும்; அறுவடைக்குப் பிறகு pH சோதிக்கவும்.",
        },
    ),
    _rule(
        "alkaline_soil",
        "warning",
        lambda ctx: ctx["ph"] > 7.8,
        {
            "en": "Soil is alkaline (pH above 7.8). Add gypsum with organic matter and prefer tolerant crops until the pH is corrected.",
            "hi": "मिट्टी क्षारीय है (pH 7.8 से अधिक)। जिप्सम के साथ जैविक खाद डालें और pH सुधरने तक सहनशील फसलें चुनें।",
            "ta": "மண் காரத்தன்மை கொண்டது (pH 7.8க்கு மேல்). ஜிப்சம் மற்றும் கரிமப்பொருள் சேர்க்கவும்; pH சரியாகும் வரை தாங்கும் பயிர்களைத் தேர்வு செய்யவும்.",
        },
    ),
    _rule(
        "low_rainfall",
        "caution",
        lambda ctx: ctx["rainfall"] < 60,
        {
            "en": "Rainfall is low for this crop. Plan supplemental irrigation at critical stages and mulch to conserve soil moisture.",
            "hi": "इस फसल के लिए वर्षा कम है। महत्वपूर्ण अवस्थाओं में पूरक सिंचाई करें और नमी बचाने के लिए मल्चिंग करें।",
            "ta": "இந்தப் பயிருக்கு மழை குறைவு. முக்கிய நிலைகளில் கூடுதல் நீர்ப்பாசனம் செய்யவும்; ஈரப்பதத்தைக் காக்க மல்ச் இடவும்.",
        },
    ),
    _rule(
        "heavy_rainfall",
        "caution",
        lambda ctx: ctx["rainfall"] > 250,
        {
            "en": "Rainfall is very high. Ensure field drainage and raised beds to avoid waterlogging and root rot.",
            "hi": "वर्षा बहुत अधिक है। जलभराव और जड़ गलन से बचने के लिए जल निकास और ऊँची क्यारियाँ बनाएँ।",
            "ta": "மழை மிக அதிகம். நீர்த்தேக்கமும் வேர் அழுகலும் தவிர்க்க வயலில் வடிகால் மற்றும் உயர்த்திய பாத்திகள் அமைக்கவும்.",
        },
    ),
    _rule(
        "humid_disease_risk",
        "caution",
        lambda ctx: ctx["humidity"] > 85 and 18 <= ctx["temperature"] <= 32,
        {
            "en": "High humidity with mild temperature favours fungal leaf diseases. Scout weekly and avoid late-evening irrigation.",
            "hi": "अधिक आर्द्रता और हल्का तापमान फफूंद जनित पत्ती रोगों के लिए अनुकूल है। साप्ताहिक निरीक्षण करें और देर शाम सिंचाई न करें।",
            "ta": "அதிக ஈரப்பதமும் மிதமான வெப்பநிலையும் பூஞ்சை இலை நோய்களுக்கு ஏற்றது. வாரந்தோறும் கண்காணிக்கவும்; மாலை நேர நீர்ப்பாசனம் தவிர்க்கவும்.",
        },
    ),
    _rule(
        "heat_stress",
        "caution",
        lambda ctx: ctx["temperature"] > 36,
        {
            "en": "Temperature above 36 °C can cause heat stress at flowering. Irrigate in the early morning and keep mulch on the soil surface.",
            "hi": "36 °C से अधिक तापमान फूल आने के समय ताप तनाव दे सकता है। सुबह जल्दी सिंचाई करें और मिट्टी पर मल्च रखें।",
            "ta": "36 °Cக்கு மேல் வெப்பநிலை பூக்கும் நிலையில் வெப்ப அழுத்தத்தை ஏற்படுத்தும். அதிகாலையில் நீர்ப்பாசனம் செய்து மண்ணில் மல்ச் இடவும்.",
        },
    ),
]


def crop_advisories(context: dict[str, float]) -> list[dict[str, str]]:
    """Evaluate every agronomic rule against the measured field context."""
    advisories: list[dict[str, str]] = []
    for rule in CROP_RULES:
        condition = rule["condition"]
        if callable(condition) and condition(context):
            advisories.append(
                {
                    "id": str(rule["id"]),
                    "level": str(rule["level"]),
                    "message": dict(rule["message"]),
                }
            )
    return advisories


def crop_metadata(crop_key: str) -> dict[str, object]:
    """Return catalogue information for one crop key (empty dict if unknown)."""
    info = CROP_INFO.get(crop_key)
    if not info:
        return {}
    family = str(info["family"])
    season = str(info["season"])
    return {
        "key": crop_key,
        "names": info["names"],
        "scientific": info["scientific"],
        "family": {"key": family, "labels": FAMILY_LABELS[family]},
        "season": {"key": season, "labels": SEASON_LABELS[season]},
    }


def disease_metadata(disease_key: str) -> dict[str, object]:
    """Return catalogue information for one maize disease key."""
    info = DISEASE_INFO.get(disease_key)
    if not info:
        return {}
    return {
        "key": disease_key,
        "names": info["names"],
        "pathogen": info["pathogen"],
        "severity_weight": info["severity_weight"],
        "symptoms": info["symptoms"],
        "management": info["management"],
    }


def severity_band(disease_key: str, lesion_ratio: float, confidence: float) -> dict[str, object]:
    """Heuristic severity estimate combining class prior and observed lesions.

    Deliberately transparent: severity = class weight x observed lesion load,
    damped by model confidence. It is an *advisory* signal, not a phytopathology
    diagnosis, and the UI states this explicitly.
    """
    weight = float(DISEASE_INFO.get(disease_key, {}).get("severity_weight", 0.5))
    if disease_key == "healthy":
        score = 0.0
    else:
        lesion_component = min(max(lesion_ratio, 0.0) / 0.45, 1.0)
        score = weight * (0.55 + 0.45 * lesion_component) * (0.6 + 0.4 * confidence)

    if score < 0.15:
        band = "low"
    elif score < 0.45:
        band = "moderate"
    elif score < 0.70:
        band = "high"
    else:
        band = "severe"

    return {
        "score": round(float(score), 3),
        "band": band,
        "lesion_ratio": round(float(lesion_ratio), 4),
    }


# ---------------------------------------------------------------------------
# Feature labels for explainability output
# ---------------------------------------------------------------------------
FEATURE_LABELS: dict[str, dict[str, str]] = {
    "N": {"en": "Nitrogen", "hi": "नाइट्रोजन", "ta": "நைட்ரஜன்"},
    "P": {"en": "Phosphorus", "hi": "फॉस्फोरस", "ta": "பாஸ்பரஸ்"},
    "K": {"en": "Potassium", "hi": "पोटैशियम", "ta": "பொட்டாசியம்"},
    "temperature": {"en": "Temperature", "hi": "तापमान", "ta": "வெப்பநிலை"},
    "humidity": {"en": "Humidity", "hi": "आर्द्रता", "ta": "ஈரப்பதம்"},
    "ph": {"en": "Soil pH", "hi": "मिट्टी का pH", "ta": "மண் pH"},
    "rainfall": {"en": "Rainfall", "hi": "वर्षा", "ta": "மழைப்பொழிவு"},
}

FEATURE_UNITS: dict[str, str] = {
    "N": "kg/ha",
    "P": "kg/ha",
    "K": "kg/ha",
    "temperature": "°C",
    "humidity": "%",
    "ph": "",
    "rainfall": "mm",
}

SEVERITY_LABELS: dict[str, dict[str, str]] = {
    "low": {"en": "Low", "hi": "कम", "ta": "குறைவு"},
    "moderate": {"en": "Moderate", "hi": "मध्यम", "ta": "மிதமானது"},
    "high": {"en": "High", "hi": "अधिक", "ta": "அதிகம்"},
    "severe": {"en": "Severe", "hi": "गंभीर", "ta": "கடுமையானது"},
}

# ---------------------------------------------------------------------------
# Canned advisories emitted by the services
# ---------------------------------------------------------------------------
ADVISORY_LOW_CONFIDENCE_CROP: dict[str, str] = {
    "en": "Model confidence is moderate. Treat this as a shortlist and confirm with a soil test or your local agriculture officer.",
    "hi": "मॉडल का भरोसा मध्यम है। इसे संभावित फसलों की सूची मानें और मिट्टी जाँच या स्थानीय कृषि अधिकारी से पुष्टि करें।",
    "ta": "மாதிரியின் நம்பகத்தன்மை மிதமானது. இதை ஒரு பட்டியலாகக் கருதி, மண் பரிசோதனை அல்லது உள்ளூர் வேளாண் அதிகாரியிடம் உறுதிப்படுத்தவும்.",
}

ADVISORY_OUT_OF_DISTRIBUTION: dict[str, str] = {
    "en": "These readings are unusual for all crops in the training data. Re-check the sensor values before acting on this recommendation.",
    "hi": "ये मान प्रशिक्षण डेटा की सभी फसलों के लिए असामान्य हैं। सिफारिश पर अमल से पहले सेंसर मान दोबारा जाँचें।",
    "ta": "இந்த அளவீடுகள் பயிற்சித் தரவில் உள்ள அனைத்து பயிர்களுக்கும் அசாதாரணமானவை. பரிந்துரையைப் பின்பற்றும் முன் உணரி மதிப்புகளை மீண்டும் சரிபார்க்கவும்.",
}

ADVISORY_LOW_CONFIDENCE_DISEASE: dict[str, str] = {
    "en": "Confidence is low. Retake the photo in daylight with one affected leaf filling the frame, and confirm with an extension officer before spraying.",
    "hi": "भरोसा कम है। दिन के प्रकाश में एक प्रभावित पत्ती को फ्रेम में भरकर फोटो दोबारा लें और छिड़काव से पहले कृषि विस्तार अधिकारी से पुष्टि करें।",
    "ta": "நம்பகத்தன்மை குறைவு. பகல் வெளிச்சத்தில் பாதிக்கப்பட்ட ஒரு இலையை முழு படத்தில் வருமாறு மீண்டும் புகைப்படம் எடுத்து, தெளிப்பதற்கு முன் வேளாண் அதிகாரியிடம் உறுதிப்படுத்தவும்.",
}

ADVISORY_LEAF_TOO_SMALL: dict[str, str] = {
    "en": "Little leaf area was detected. Fill the frame with a single leaf against a plain background for a reliable result.",
    "hi": "पत्ती का क्षेत्र बहुत कम मिला। भरोसेमंद परिणाम के लिए एक पत्ती को सादे पृष्ठभूमि पर फ्रेम में भरें।",
    "ta": "இலைப்பரப்பு மிகக் குறைவாக உள்ளது. நம்பகமான முடிவுக்கு ஒரு இலையை எளிய பின்னணியில் படத்தில் நிரப்பவும்.",
}

ADVISORY_SCOUTING: dict[str, str] = {
    "en": "Scout 10 plants across the field in a W pattern; disease on the lower canopy often appears two weeks before the upper leaves show symptoms.",
    "hi": "खेत में W आकार में 10 पौधों का निरीक्षण करें; निचली पत्तियों का रोग ऊपरी पत्तियों के लक्षण दिखने से लगभग दो सप्ताह पहले दिखता है।",
    "ta": "வயலில் W வடிவில் 10 செடிகளைப் பரிசோதிக்கவும்; கீழ் இலைகளின் நோய் மேல் இலைகளில் அறிகுறிகள் தோன்றுவதற்கு இரண்டு வாரங்கள் முன்பே தெரியும்.",
}


def advisory(advisory_id: str, level: str, messages: dict[str, str]) -> dict[str, object]:
    """Uniform advisory envelope used by both services."""
    return {"id": advisory_id, "level": level, "message": dict(messages)}
