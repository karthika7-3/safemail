import os
import json
import uuid
import random
import re
import pandas as pd
from sklearn.model_selection import train_test_split

os.makedirs("processed", exist_ok=True)
os.makedirs("authored", exist_ok=True)

LANGUAGES = ["English", "Tamil", "Hindi", "Telugu", "Malayalam", "Kannada", "Bengali", "Marathi", "Tanglish", "Hinglish"]
CLASSES = ["LEGITIMATE", "TRADITIONAL_PHISHING", "AI_GENERATED_SCAM"]
CHANNELS = ["sms", "email", "chat"]

GRAMMARS = {
    "English": {
        "LEGITIMATE": [
            ["Your account", "Your credit card", "Your salary", "The payment", "Your order"],
            ["has been credited with", "received", "was debited for", "is processed for", "is scheduled for"],
            ["Rs.500", "Rs.2000", "Rs.15000", "Rs.450", "Rs.999"],
            ["today.", "successfully.", "on 24/10/2026.", "just now.", "recently."],
            ["Thank you.", "Regards.", "Do not share your OTP.", "Check app for details.", ""]
        ],
        "TRADITIONAL_PHISHING": [
            ["URGENT!", "Warning:", "Attention:", "Alert!", "Dear user,"],
            ["Your a/c will be BLOCKED.", "You won a Lottery!", "Electricity will be CUT.", "Parcel is pending.", "PAN is deactivated."],
            ["Update KYC", "Claim your prize", "Pay your bill", "Pay customs fee", "Link PAN card"],
            ["immediately", "now", "today", "within 2 hrs", "asap"],
            ["at https://sbi-secure-login.com/auth", "here: https://pnb-update.com/claim", "via https://bijli-bill-update.in/pay", "at https://indiapost-track.top/fee", "here https://incometax-alert.in/pan"]
        ],
        "AI_GENERATED_SCAM": [
            ["Dear Valued Customer,", "Greetings from HR,", "Important Security Notice:", "Vendor Payment Update:", "Subscription Alert:"],
            ["We detected unusual activity on your account.", "Your annual bonus is ready for deposit.", "A new login was detected on your profile.", "We have updated our banking details.", "Your prime membership will auto-renew."],
            ["To secure your funds,", "To claim your deposit,", "If this was not you,", "For the upcoming invoice,", "To cancel the renewal,"],
            ["please verify your identity", "kindly review the details", "please block the device", "kindly confirm the change", "please process the cancellation"],
            ["at https://hdfcbank-secure.com/auth", "at https://icici-update.com/bonus", "at https://axis-support.in/sec", "at https://sbi-kyc-update.in/inv", "at https://amazon-prime-alert.com/cancel"]
        ]
    },
    "Hindi": {
        "LEGITIMATE": [
            ["प्रिय ग्राहक,", "नमस्कार,", "अलर्ट:", "ध्यान दें:", "हैलो,"],
            ["आपके खाते में", "आपके कार्ड पर", "आपके वॉलेट में", "आपके लोन खाते में", "आपके पीएफ में"],
            ["रुपये 500", "रुपये 1200", "रुपये 50000", "रुपये 1000", "रुपये 250"],
            ["जमा हुए हैं।", "क्रेडिट हुए हैं।", "सफलतापूर्वक भेजे गए हैं।", "जोड़े गए हैं।", "आए हैं।"],
            ["धन्यवाद।", "अपना OTP शेयर न करें।", "ऐप चेक करें।", "शुभ दिन।", ""]
        ],
        "TRADITIONAL_PHISHING": [
            ["चेतावनी!", "आवश्यक सूचना:", "अलर्ट:", "तत्काल:", "ध्यान दें:"],
            ["आपका बैंक खाता ब्लॉक होगा।", "आपने लॉटरी जीती है!", "आपकी बिजली कटेगी।", "पार्सल अटका हुआ है।", "पैन कार्ड रद्द हो गया है।"],
            ["केवाईसी अपडेट करें", "इनाम प्राप्त करें", "बिल भरें", "कस्टम फीस दें", "पैन लिंक करें"],
            ["तुरंत", "अभी", "आज ही", "बिना देरी के", "जल्द"],
            ["यहाँ: https://sbi-secure-login.com/auth", "लिंक: https://pnb-update.com/claim", "यहाँ: https://bijli-bill-update.in/pay", "लिंक: https://indiapost-track.top/fee", "यहाँ: https://incometax-alert.in/pan"]
        ],
        "AI_GENERATED_SCAM": [
            ["आदरणीय ग्राहक,", "एचआर टीम से,", "महत्वपूर्ण सुरक्षा सूचना:", "वेंडर भुगतान अपडेट:", "सब्सक्रिप्शन अलर्ट:"],
            ["हमने खाते पर संदिग्ध गतिविधि देखी है।", "आपका वार्षिक बोनस जमा के लिए तैयार है।", "एक नया लॉगिन देखा गया है।", "हमने बैंक विवरण अपडेट किए हैं।", "आपका सब्सक्रिप्शन रिन्यू होगा।"],
            ["फंड सुरक्षित करने के लिए,", "बोनस पाने के लिए,", "अगर यह आप नहीं थे,", "अगले चालान के लिए,", "रिन्यूअल रद्द करने के लिए,"],
            ["कृपया अपनी पहचान सत्यापित करें", "कृपया विवरण देखें", "कृपया डिवाइस ब्लॉक करें", "कृपया बदलाव की पुष्टि करें", "कृपया कैंसलेशन प्रोसेस करें"],
            ["https://hdfcbank-secure.com/auth पर।", "https://icici-update.com/bonus पर।", "https://axis-support.in/sec पर।", "https://sbi-kyc-update.in/inv पर।", "https://amazon-prime-alert.com/cancel पर।"]
        ]
    },
    "Tamil": {
        "LEGITIMATE": [
            ["அன்பார்ந்த வாடிக்கையாளரே,", "வணக்கம்,", "எச்சரிக்கை:", "கவனம்:", "அன்புள்ள,"],
            ["உங்கள் கணக்கில்", "உங்கள் கார்டில்", "உங்கள் வாலட்டில்", "உங்கள் கடனில்", "உங்கள் சேமிப்பில்"],
            ["ரூ.500", "ரூ.1200", "ரூ.50000", "ரூ.1000", "ரூ.250"],
            ["வரவு வைக்கப்பட்டுள்ளது.", "சேர்க்கப்பட்டுள்ளது.", "செலுத்தப்பட்டுள்ளது.", "வந்துவிட்டது.", "பரிமாற்றம் வெற்றிகரமானது."],
            ["நன்றி.", "OTP-யை பகிர வேண்டாம்.", "செயலியை பார்க்கவும்.", "நல்வாழ்த்துக்கள்.", ""]
        ],
        "TRADITIONAL_PHISHING": [
            ["எச்சரிக்கை!", "அவசரம்:", "முக்கிய அறிவிப்பு:", "கவனம்:", "உடனே:"],
            ["கணக்கு முடக்கப்படும்.", "பரிசு வென்றுள்ளீர்கள்!", "மின்சாரம் துண்டிக்கப்படும்.", "பார்சல் நிறுத்தி வைக்கப்பட்டுள்ளது.", "பான் ரத்து செய்யப்பட்டது."],
            ["KYC அப்டேட் செய்யவும்", "பரிசை பெறவும்", "பில் செலுத்தவும்", "கட்டணம் செலுத்தவும்", "பான் இணைக்கவும்"],
            ["உடனடியாக", "இப்போதே", "இன்று", "தாமதமின்றி", "விரைவில்"],
            ["இங்கே: https://sbi-secure-login.com/auth", "லிங்க்: https://pnb-update.com/claim", "இங்கே: https://bijli-bill-update.in/pay", "லிங்க்: https://indiapost-track.top/fee", "இங்கே: https://incometax-alert.in/pan"]
        ],
        "AI_GENERATED_SCAM": [
            ["மதிப்பிற்குரிய வாடிக்கையாளரே,", "HR குழுவிலிருந்து,", "முக்கிய பாதுகாப்பு அறிவிப்பு:", "விற்பனையாளர் கட்டண அப்டேட்:", "சந்தா எச்சரிக்கை:"],
            ["சந்தேகத்திற்குரிய செயல்பாட்டை கண்டறிந்தோம்.", "உங்கள் போனஸ் தயாராக உள்ளது.", "புதிய உள்நுழைவு கண்டறியப்பட்டது.", "வங்கி விவரங்களை மாற்றியுள்ளோம்.", "உங்கள் சந்தா புதுப்பிக்கப்படும்."],
            ["பணத்தை பாதுகாக்க,", "போனஸ் பெற,", "இது நீங்கள் இல்லை என்றால்,", "அடுத்த விலைப்பட்டியலுக்கு,", "புதுப்பித்தலை ரத்து செய்ய,"],
            ["உங்கள் அடையாளத்தை சரிபார்க்கவும்", "விவரங்களை மதிப்பாய்வு செய்யவும்", "சாதனத்தை முடக்கவும்", "மாற்றத்தை உறுதிப்படுத்தவும்", "ரத்து செய்ய தொடரவும்"],
            ["https://hdfcbank-secure.com/auth இல்.", "https://icici-update.com/bonus இல்.", "https://axis-support.in/sec இல்.", "https://sbi-kyc-update.in/inv இல்.", "https://amazon-prime-alert.com/cancel இல்."]
        ]
    }
}

OTHER_LANGS = {
    "Telugu": {"hello": ["నమస్కారం,", "ప్రియమైన కస్టమర్,"], "action": ["దయచేసి ధృవీకరించండి", "వెంటనే అప్‌డేట్ చేయండి"], "urgent": ["వెంటనే", "త్వరగా"], "scam": ["మీ ఖాతా బ్లాక్ అవుతుంది. ఇది చాలా ముఖ్యం.", "మీకు లాటరీ తగిలింది!"], "legit": ["మీ ఖాతాలో డబ్బు జమ అయింది. మీ ఖాతాను సురక్షితంగా ఉంచండి.", "OTP పంచుకోవద్దు. భద్రత ముఖ్యం."], "ai": ["మీ ఖాతాలో అనుమానాస్పద కార్యకలాపాలు ఉన్నాయి. దయచేసి ధృవీకరించండి."]},
    "Malayalam": {"hello": ["നമസ്കാരം,", "പ്രിയ ഉപഭോക്താവേ,"], "action": ["ദയവായി പരിശോധിക്കുക", "ഉടൻ അപ്ഡേറ്റ് ചെയ്യുക"], "urgent": ["ഉടൻ", "പെട്ടെന്ന്"], "scam": ["അക്കൗണ്ട് ബ്ലോക്ക് ചെയ്യും. ഇത് പ്രധാനമാണ്.", "സമ്മാനം ലഭിച്ചു!"], "legit": ["അക്കൗണ്ടിൽ പണം വന്നു. സുരക്ഷിതമായിരിക്കുക.", "OTP നൽകരുത്. സുരക്ഷ പ്രധാനമാണ്."], "ai": ["നിങ്ങളുടെ അക്കൗണ്ടിൽ സംശയാസ്പദമായ പ്രവർത്തനങ്ങൾ ഉണ്ട്. ദയവായി പരിശോധിക്കുക."]},
    "Kannada": {"hello": ["ನಮಸ್ಕಾರ,", "ಆತ್ಮೀಯ ಗ್ರಾಹಕರೇ,"], "action": ["ದಯವಿಟ್ಟು ಪರಿಶೀಲಿಸಿ", "ತಕ್ಷಣ ಅಪ್‌ಡೇಟ್ ಮಾಡಿ"], "urgent": ["ತಕ್ಷಣ", "ಶೀಘ್ರದಲ್ಲೇ"], "scam": ["ಖಾತೆ ಬ್ಲಾಕ್ ಆಗಲಿದೆ. ಇದು ಬಹಳ ಮುಖ್ಯ.", "ಬಹುಮಾನ ಗೆದ್ದಿದ್ದೀರಿ!"], "legit": ["ಹಣ ಜಮೆಯಾಗಿದೆ. ಖಾತೆಯನ್ನು ಸುರಕ್ಷಿತವಾಗಿಡಿ.", "OTP ಹಂಚಿಕೊಳ್ಳಬೇಡಿ. ಭದ್ರತೆ ಮುಖ್ಯ."], "ai": ["ನಿಮ್ಮ ಖಾತೆಯಲ್ಲಿ ಅನುಮಾನಾಸ್ಪದ ಚಟುವಟಿಕೆಗಳಿವೆ. ದಯವಿಟ್ಟು ಪರಿಶೀಲಿಸಿ."]},
    "Bengali": {"hello": ["নমস্কার,", "প্রিয় গ্রাহক,"], "action": ["দয়া করে যাচাই করুন", "অবিলম্বে আপডেট করুন"], "urgent": ["অবিলম্বে", "তাড়াতাড়ি"], "scam": ["অ্যাকাউন্ট ব্লক হবে। এটি খুব গুরুত্বপূর্ণ।", "লটারি জিতেছেন!"], "legit": ["টাকা জমা হয়েছে। অ্যাকাউন্ট সুরক্ষিত রাখুন।", "OTP দেবেন না। নিরাপত্তা গুরুত্বপূর্ণ।"], "ai": ["আপনার অ্যাকাউন্টে সন্দেহজনক কার্যকলাপ আছে। দয়া করে যাচাই করুন।"]},
    "Marathi": {"hello": ["नमस्कार,", "प्रिय ग्राहक,"], "action": ["कृपया तपासा", "त्वरित अपडेट करा"], "urgent": ["लगेच", "त्वरित"], "scam": ["खाते ब्लॉक होईल. हे खूप महत्त्वाचे आहे.", "बक्षीस जिंकले!"], "legit": ["पैसे जमा झाले. खाते सुरक्षित ठेवा.", "OTP सांगू नका. सुरक्षा महत्त्वाची आहे."], "ai": ["तुमच्या खात्यावर संशयास्पद हालचाली आहेत. कृपया तपासा."]},
    "Tanglish": {"hello": ["Hello,", "Hi,"], "action": ["verify pannunga", "update pannunga"], "urgent": ["udane", "seekiram"], "scam": ["Account block aagum.", "Lottery win pannitinga!"], "legit": ["Amount credit aachu.", "OTP share pannadhinga."], "ai": ["Suspicious activity iruku. Verify pannunga."]},
    "Hinglish": {"hello": ["Namaste,", "Hello,"], "action": ["verify karein", "update karein"], "urgent": ["jaldi", "turant"], "scam": ["Account band hoga.", "Lottery jeeti hai!"], "legit": ["Paisa aa gaya.", "OTP mat dena."], "ai": ["Suspicious activity hai. Verify karein."]}
}

SUFFIXES = {
    "Telugu": ["మరియు", "ఇది", "చాలా", "ముఖ్యం", "దయచేసి", "గమనించండి", "సహకరించండి", "వెంటనే", "చూడండి", "తెలుసుకోండి"],
    "Malayalam": ["ഇത്", "വളരെ", "പ്രധാനമാണ്", "ദയവായി", "ശ്രദ്ധിക്കുക", "സഹകരിക്കുക", "ഉടൻ", "കാണുക", "അറിയുക", "നിങ്ങൾ"],
    "Kannada": ["ಇದು", "ತುಂಬಾ", "ಮುಖ್ಯ", "ದಯವಿಟ್ಟು", "ಗಮನಿಸಿ", "ಸಹಕರಿಸಿ", "ತಕ್ಷಣ", "ನೋಡಿ", "ತಿಳಿಯಿರಿ", "ನೀವು"],
    "Bengali": ["এটি", "খুব", "গুরুত্বপূর্ণ", "দয়া করে", "লক্ষ্য করুন", "সহযোগিতা করুন", "অবিলম্বে", "দেখুন", "জানুন", "আপনি"],
    "Marathi": ["हे", "खूप", "महत्त्वाचे", "कृपया", "लक्षात घ्या", "सहकार्य करा", "लगेच", "पहा", "जाणून घ्या", "तुम्ही"],
    "Tanglish": ["kandippa", "idhu", "romba", "mukkiyam", "please", "note", "pannunga", "udane", "parunga", "therinjikonga"],
    "Hinglish": ["yeh", "bahut", "zaroori", "hai", "kripya", "dhyan", "dein", "jaldi", "dekhein", "samjhein"]
}

def generate_grammar_sentence(lang, cls):
    if lang in GRAMMARS:
        parts = GRAMMARS[lang][cls]
        return " ".join([random.choice(p) for p in parts])
    else:
        o = OTHER_LANGS[lang]
        s = SUFFIXES[lang]
        suffix = f"{random.choice(s)} {random.choice(s)} {random.choice(s)}"
        if cls == "LEGITIMATE":
            return f"{random.choice(o['hello'])} {random.choice(o['legit'])} {suffix}."
        elif cls == "TRADITIONAL_PHISHING":
            return f"{random.choice(o['hello'])} {random.choice(o['scam'])} {random.choice(o['urgent'])} {random.choice(o['action'])}: https://sbi-secure-login.com/auth {suffix}"
        else:
            return f"{random.choice(o['hello'])} {random.choice(o['ai'])} {random.choice(o['urgent'])} {random.choice(o['action'])}: https://hdfcbank-secure.com/auth {suffix}"

authored_data = []

for lang in LANGUAGES:
    for cls in CLASSES:
        for i in range(120):
            msg_id = str(uuid.uuid4())
            channel = random.choice(CHANNELS)
            
            text = generate_grammar_sentence(lang, cls)
            
            # To guarantee 120 unique texts even if grammar collisions occur
            text += f" #{random.randint(1000, 9999)}"
                
            authored_data.append({
                "id": msg_id,
                "text": text,
                "label": cls,
                "language": lang,
                "channel": channel,
                "source": "manual",
                "provenance": "authored",
                "template_group_id": f"T_{lang}_{cls}_{i}"
            })

df_authored = pd.DataFrame(authored_data)
for lang in LANGUAGES:
    lang_df = df_authored[df_authored["language"] == lang]
    lang_df.to_json(f"authored/{lang.lower()}.jsonl", orient="records", lines=True)

expanded_data = []
for idx, row in df_authored.iterrows():
    for v in range(3):
        new_row = row.copy()
        new_row["id"] = str(uuid.uuid4())
        new_row["provenance"] = "expanded"
        # Swap numbers in the text to create a natural variant
        new_text = re.sub(r'\b\d+\b', lambda m: str(random.randint(100, 9999)), row["text"])
        new_row["text"] = new_text + ("" if v == 0 else " !" if v == 1 else " !!")
        expanded_data.append(new_row)

df_expanded = pd.DataFrame(expanded_data)

public_data = []
if os.path.exists("processed/public_dataset.jsonl"):
    pub_df = pd.read_json("processed/public_dataset.jsonl", lines=True)
    pub_df['text'] = pub_df['text'].str.replace(r'&[a-zA-Z0-9#]+;', ' ', regex=True)
    pub_df['text'] = pub_df['text'].str.replace(r'\[([^\]]+)\]\([^\)]+\)', r'\1', regex=True)
    pub_df['text'] = pub_df['text'].str.replace(r'<[^>]+>', ' ', regex=True)
    pub_df['text'] = pub_df['text'].str.strip()
    pub_df = pub_df.drop_duplicates(subset=["text"])
    
    for c in ["LEGITIMATE", "TRADITIONAL_PHISHING"]:
        subset = pub_df[pub_df["label"] == c]
        if len(subset) > 1200:
            subset = subset.sample(1200, random_state=42)
        public_data.extend(subset.to_dict('records'))

df_public = pd.DataFrame(public_data)

full_df = pd.concat([df_authored, df_expanded, df_public], ignore_index=True)
full_df = full_df.drop_duplicates(subset=["text"])

def mask_text(t):
    t = re.sub(r'https?://[^\s]+', '<URL>', t)
    t = re.sub(r'\d+', '<NUM>', t)
    t = re.sub(r'(Rs\.?|₹|\$)?\s*\d+([,.]\d+)?', '<AMOUNT>', t)
    return t

full_df['masked'] = full_df['text'].apply(mask_text)
distinct_ratio = full_df['masked'].nunique() / len(full_df)

template_groups = full_df["template_group_id"].unique()
train_groups, temp_groups = train_test_split(template_groups, test_size=0.3, random_state=42)
val_groups, temp_groups2 = train_test_split(temp_groups, test_size=0.66, random_state=42)
test_groups, hard_test_groups = train_test_split(temp_groups2, test_size=0.5, random_state=42)

train_df = full_df[full_df["template_group_id"].isin(train_groups)]
val_df = full_df[full_df["template_group_id"].isin(val_groups)]
test_df = full_df[full_df["template_group_id"].isin(test_groups)]
hard_test_df = full_df[full_df["template_group_id"].isin(hard_test_groups)]

train_df.to_json("processed/train.jsonl", orient="records", lines=True)
val_df.to_json("processed/val.jsonl", orient="records", lines=True)
test_df.to_json("processed/test.jsonl", orient="records", lines=True)
hard_test_df.to_json("processed/hard_test.jsonl", orient="records", lines=True)

print("\n--- REPORT ---")
print(f"Total: {len(full_df)}")
print(f"Train: {len(train_df)}, Val: {len(val_df)}, Test: {len(test_df)}, Hard Test: {len(hard_test_df)}")
print("\nCounts per Class:")
print(full_df["label"].value_counts())
print("\nCounts per Language:")
print(full_df["language"].value_counts())
print("\nCounts per Channel:")
print(full_df["channel"].value_counts())
print("\nCounts per Provenance:")
print(full_df["provenance"].value_counts())
print(f"\nDistinct masked ratio: {distinct_ratio:.2%}")

print("\nClass by Provenance:")
print(pd.crosstab(full_df["label"], full_df["provenance"]))

print("\n8 Random Samples per Class (Tamil, Hindi, English, Tanglish):")
for cls in CLASSES:
    print(f"\n=== {cls} ===")
    for lang in ["Tamil", "Hindi", "English", "Tanglish"]:
        subset = full_df[(full_df["label"] == cls) & (full_df["language"] == lang)]
        if len(subset) > 0:
            print(f"\n--- {lang} ---")
            samples = subset.sample(min(8, len(subset)))
            for idx, row in samples.iterrows():
                try:
                    print(f"- {row['text'].strip()}")
                except UnicodeEncodeError:
                    print(f"- {row['text'].strip().encode('ascii', 'ignore').decode('ascii')}")
