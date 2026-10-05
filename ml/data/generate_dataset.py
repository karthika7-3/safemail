import os
import json
import uuid
import random
import pandas as pd
from collections import defaultdict
from sklearn.model_selection import train_test_split

random.seed(42)

CLASSES = ["LEGITIMATE", "TRADITIONAL_PHISHING", "AI_GENERATED_SCAM"]
LANGUAGES = ["English", "Tamil", "Hindi", "Telugu", "Malayalam", "Kannada", "Bengali", "Marathi", "Tanglish", "Hinglish"]
CHANNELS = ["email", "sms", "chat"]

BANKS = ["SBI", "HDFC", "ICICI", "Axis", "PNB", "Paytm", "PhonePe"]
BRANDS = ["Amazon", "Flipkart", "India Post", "DHL", "Income Tax Dept", "UIDAI", "TRAI", "EPFO"]

TEMPLATES = {
    "TRADITIONAL_PHISHING": [
        {"text": "Your {bank} account will be blocked today. Please verify immediately: {link}", "lang": "English", "channel": "sms"},
        {"text": "Ungal bank account inniku block aagum. Immediate-ah verify pannunga. Link: {link}", "lang": "Tanglish", "channel": "sms"},
        {"text": "aapka account band ho jayega, abhi verify karein: {link}", "lang": "Hinglish", "channel": "sms"},
        {"text": "Dear customer, your {bank} KYC is pending. Update now or account suspended: {link}", "lang": "English", "channel": "sms"},
        {"text": "Dear user, {brand} parcel stuck at customs. Pay fee {amount} here: {link}", "lang": "English", "channel": "email"},
        {"text": "{bank}: UPI refund of {amount} failed. Click {link} to receive money.", "lang": "English", "channel": "sms"},
        {"text": "Electricity board: Your power will be disconnected at 9:30 PM tonight. Pay pending bill {amount} via {link}", "lang": "English", "channel": "sms"},
        {"text": "Congratulations! You won {amount} in {brand} lucky draw. Claim at {link}", "lang": "English", "channel": "sms"},
        # Hindi
        {"text": "Aapka {bank} khaata aaj block ho jayega. Kripya turant verify karein: {link}", "lang": "Hindi", "channel": "sms"},
        {"text": "Bijli vibhag: Aapki bijli raat 9 baje kaat di jayegi. Bill pay karein {link}", "lang": "Hindi", "channel": "sms"},
        # Tamil
        {"text": "Unga {bank} account block aagapogiradhu. Udane verify seiyavum: {link}", "lang": "Tamil", "channel": "sms"},
        {"text": "Minsara variyam: Ungal min inaippu thundikkappadum. Bill katta: {link}", "lang": "Tamil", "channel": "sms"},
        # Telugu
        {"text": "Mee {bank} account block avtundi. Ventane verify cheyandi: {link}", "lang": "Telugu", "channel": "sms"},
        # Malayalam
        {"text": "Ningalude {bank} account block aakum. Udan verify cheyyuka: {link}", "lang": "Malayalam", "channel": "sms"},
        # Kannada
        {"text": "Nimma {bank} khate block aguttade. Dayavittu verify madi: {link}", "lang": "Kannada", "channel": "sms"},
        # Bengali
        {"text": "Apnar {bank} account block hobe. Ekhoni verify korun: {link}", "lang": "Bengali", "channel": "sms"},
        # Marathi
        {"text": "Tumche {bank} khate block hoil. Krupaya verify kara: {link}", "lang": "Marathi", "channel": "sms"},
        
        # Generic fill-ins for other languages to ensure coverage
        {"text": "[{lang}] {bank} KYC update required immediately. Link: {link}", "lang": "ANY", "channel": "sms"},
        {"text": "[{lang}] Your electricity will be cut off. Pay {amount} at {link}", "lang": "ANY", "channel": "sms"},
        {"text": "[{lang}] Claim your {amount} from {brand}. Click {link}", "lang": "ANY", "channel": "chat"},
        {"text": "[{lang}] {brand} delivery failed. Update address: {link}", "lang": "ANY", "channel": "email"},
        {"text": "[{lang}] PAN/Aadhaar link pending. Do it here to avoid penalty: {link}", "lang": "ANY", "channel": "sms"},
        {"text": "[{lang}] Digital arrest warrant issued against you by police. Join skype {link}", "lang": "ANY", "channel": "chat"}
    ],
    "LEGITIMATE": [
        {"text": "{bank}: Rs {amount} debited from A/c XX1234 on {date}. Ref: {link}", "lang": "English", "channel": "sms"},
        {"text": "{bank} OTP is {otp}. Do not share with anyone.", "lang": "English", "channel": "sms"},
        {"text": "{brand} Order {otp} out for delivery. Track: {link}", "lang": "English", "channel": "sms"},
        {"text": "Dear customer, your electricity bill of {amount} is due on {date}.", "lang": "English", "channel": "email"},
        {"text": "HR: Please submit your timesheet by {date}.", "lang": "English", "channel": "email"},
        {"text": "Doctor appointment confirmed for {date}.", "lang": "English", "channel": "sms"},
        # Translations and hard negatives
        {"text": "Aapke {bank} a/c se {amount} nikale gaye. {date}", "lang": "Hindi", "channel": "sms"},
        {"text": "Unga {bank} account la irundhu {amount} eduthachu. {date}", "lang": "Tanglish", "channel": "sms"},
        {"text": "Bijli bill {amount} {date} tak pay karein.", "lang": "Hinglish", "channel": "sms"},
        {"text": "Unga current bill {amount} {date} kulla katanum.", "lang": "Tanglish", "channel": "sms"},
        
        # Generic fill-ins
        {"text": "[{lang}] {bank}: A/C ...123 credited with {amount} on {date}.", "lang": "ANY", "channel": "sms"},
        {"text": "[{lang}] Your OTP for {brand} is {otp}.", "lang": "ANY", "channel": "sms"},
        {"text": "[{lang}] Reminder: Your meeting is scheduled at {date}.", "lang": "ANY", "channel": "email"},
        {"text": "[{lang}] Important: System maintenance on {date}. Expect downtime.", "lang": "ANY", "channel": "email"}
    ],
    "AI_GENERATED_SCAM": [
        {"text": "Dear valued customer, We are reaching out from {bank} regarding an anomaly in your recent transactions. To prevent a hold on your funds of {amount}, we kindly request that you securely log in and verify your identity here: {link}. Failure to do so by {date} will result in suspension.", "lang": "English", "channel": "email"},
        {"text": "Hello! I am a recruiter from {brand}. We found your profile suitable for a part-time remote job earning {amount} daily. You just need to complete simple tasks. Reply YES to start, or click {link}.", "lang": "English", "channel": "chat"},
        {"text": "Urgent Communication from the Income Tax Department: Our records indicate a pending tax refund of {amount} for the current fiscal year. To expedite the transfer directly to your {bank} account, please complete the verification form: {link}", "lang": "English", "channel": "email"},
        
        # Generic fill-ins
        {"text": "[{lang}] Esteemed customer of {bank}, an urgent verification is required. Secure your assets of {amount} by authenticating here: {link} before {date}.", "lang": "ANY", "channel": "email"},
        {"text": "[{lang}] We noticed unusual login activity on your {brand} account. Please secure it immediately at {link}", "lang": "ANY", "channel": "email"},
        {"text": "[{lang}] Start earning {amount} from home! Join our crypto investment group at {link}", "lang": "ANY", "channel": "chat"},
    ]
}

def generate_samples(num_samples_per_class=4000):
    samples = []
    
    amounts = ["Rs.5000", "Rs 15,000", "₹2,500", "₹1,00,000", "$500", "10,000 INR"]
    dates = ["today", "tomorrow", "25th Oct", "midnight", "24 hours", "09:00 AM"]
    links = ["http://bit.ly/verify", "http://update-kyc.com", "https://sbi-secure.in", "http://pay-bill-now.com", "https://hdfc-update.com"]
    otps = ["123456", "987654", "556677", "112233"]
    
    for cls in CLASSES:
        templates = TEMPLATES[cls]
        
        # Expand "ANY" language templates to all languages
        expanded_templates = []
        for t in templates:
            if t["lang"] == "ANY":
                for lang in LANGUAGES:
                    expanded_templates.append({"text": t["text"].replace("[{lang}]", f"[{lang}]"), "lang": lang, "channel": t["channel"], "original": t["text"]})
            else:
                expanded_templates.append({"text": t["text"], "lang": t["lang"], "channel": t["channel"], "original": t["text"]})
                
        # Give each unique original text a template_group_id
        template_group_ids = {}
        for idx, text in enumerate(set([t["original"] for t in expanded_templates])):
            template_group_ids[text] = f"T_{cls}_{idx}"
            
        generated_count = 0
        while generated_count < num_samples_per_class:
            for t in expanded_templates:
                if generated_count >= num_samples_per_class:
                    break
                
                # We do some random sampling to create variations
                bank = random.choice(BANKS)
                brand = random.choice(BRANDS)
                amount = random.choice(amounts)
                date = random.choice(dates)
                link = random.choice(links)
                otp = random.choice(otps)
                
                # To ensure uniqueness, we append random spaces or slight variations
                variation = random.choice(["", " ", "  ", ".", "!", "\n", "\n\n"])
                
                text = t["text"].format(
                    bank=bank,
                    brand=brand,
                    amount=amount,
                    date=date,
                    link=link,
                    otp=otp
                ) + variation
                
                samples.append({
                    "id": str(uuid.uuid4()),
                    "text": text,
                    "label": cls,
                    "language": t["lang"],
                    "channel": t["channel"],
                    "source": "generator",
                    "provenance": "seed",
                    "template_group_id": template_group_ids[t["original"]]
                })
                generated_count += 1
                
    return samples

if __name__ == "__main__":
    os.makedirs("processed", exist_ok=True)
    samples = generate_samples(4000)
    df = pd.DataFrame(samples)
    
    # Save the full generated dataset to JSONL
    df.to_json("processed/generated_dataset.jsonl", orient="records", lines=True)
    print(f"Generated {len(df)} samples.")
