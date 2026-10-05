import os
import re
import numpy as np
import pandas as pd
from collections import Counter
from sklearn.feature_extraction.text import TfidfVectorizer
from sentence_transformers import SentenceTransformer
import joblib
from rapidfuzz import fuzz

class FeatureExtractor:
    def __init__(self, use_embeddings=True, use_tfidf=True, use_handcrafted=True, model_dir="ml/artifacts/v1"):
        self.use_embeddings = use_embeddings
        self.use_tfidf = use_tfidf
        self.use_handcrafted = use_handcrafted
        self.model_dir = model_dir
        os.makedirs(self.model_dir, exist_ok=True)
        
        self.tfidf_path = os.path.join(self.model_dir, "tfidf.joblib")
        if self.use_tfidf:
            self.tfidf = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 5), max_features=10000)
            
        self.sbert = None
        
        self.brands = ["SBI", "HDFC", "ICICI", "Axis", "PNB", "Paytm", "PhonePe", "Amazon", "Flipkart", "India Post", "DHL", "Income Tax Dept", "UIDAI", "TRAI", "EPFO"]
        
    def _get_sbert(self):
        if self.sbert is None:
            self.sbert = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
        return self.sbert
        
    def fit(self, texts):
        if self.use_tfidf:
            self.tfidf.fit(texts)
            joblib.dump(self.tfidf, self.tfidf_path)

    def load(self):
        if self.use_tfidf and os.path.exists(self.tfidf_path):
            self.tfidf = joblib.load(self.tfidf_path)

    def _extract_handcrafted(self, text, language):
        text_lower = text.lower()
        features = {}
        
        # Urgency/threat terms
        urgency_terms = ['urgent', 'immediately', 'suspend', 'block', 'action required', 'alert', 'warning', 'expire', 'udane', 'jald', 'seegram', 'turant']
        features['has_urgency'] = int(any(t in text_lower for t in urgency_terms))
        
        # Credentials/OTP/Payment
        cred_terms = ['otp', 'pin', 'password', 'cvv', 'card', 'payment', 'pay', 'rupees', 'rs', 'apk', 'install', 'download']
        features['has_cred_req'] = int(any(t in text_lower for t in cred_terms))
        
        # URLs
        urls = re.findall(r'https?://[^\s]+', text_lower)
        features['url_count'] = len(urls)
        
        shorteners = ['bit.ly', 't.co', 'tinyurl', 'is.gd', 'goo.gl', 'ow.ly']
        features['has_shortener'] = int(any(any(s in url for s in shorteners) for url in urls))
        
        suspicious_tlds = ['.xyz', '.top', '.club', '.online', '.site', '.tk']
        features['has_suspicious_tld'] = int(any(any(url.endswith(t) or t+'/' in url for t in suspicious_tlds) for url in urls))
        
        features['has_punycode'] = int('xn--' in text_lower)
        
        # Brand lookalike
        min_dist = 100.0
        if urls:
            url_str = "".join(urls)
            for brand in self.brands:
                brand_lower = brand.lower().replace(" ", "")
                # If brand is explicitly in text but URL doesn't contain the exact brand, check fuzz
                if brand_lower in text_lower and brand_lower not in url_str:
                    dist = fuzz.partial_ratio(brand_lower, url_str)
                    min_dist = min(min_dist, 100 - dist)
        features['brand_lookalike_dist'] = min_dist if min_dist != 100.0 else 0.0
        
        # Ratios
        length = len(text)
        features['length'] = length
        features['digit_ratio'] = sum(c.isdigit() for c in text) / max(1, length)
        features['upper_ratio'] = sum(c.isupper() for c in text) / max(1, length)
        features['punct_ratio'] = len(re.findall(r'[^\w\s]', text)) / max(1, length)
        
        # Stylometry
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        s_lengths = [len(s.split()) for s in sentences]
        features['sentence_len_var'] = np.var(s_lengths) if len(s_lengths) > 1 else 0.0
        
        words = re.findall(r'\w+', text_lower)
        features['ttr'] = len(set(words)) / max(1, len(words))
        
        features['repetition'] = 1 - features['ttr']
        
        formality_markers = ['dear', 'sincerely', 'regards', 'kindly', 'please']
        features['formality'] = sum(1 for w in words if w in formality_markers) / max(1, len(words))
        
        # Absence of typos (heuristic: fast check against a small dictionary would be hard, just proxy by known bad spelling in scam)
        typos = ['costumer', 'acount', 'verfiy', 'updt', 'kyc', 'plz']
        features['has_typo'] = int(any(t in text_lower for t in typos))
        
        return features

    def transform(self, texts, languages, cache_file=None):
        features_list = []
        
        if self.use_handcrafted:
            hf = pd.DataFrame([self._extract_handcrafted(t, l) for t, l in zip(texts, languages)])
            features_list.append(hf.values)
            
        if self.use_tfidf:
            tf = self.tfidf.transform(texts).toarray()
            features_list.append(tf)
            
        if self.use_embeddings:
            if cache_file and os.path.exists(cache_file):
                emb = np.load(cache_file)
            else:
                emb = self._get_sbert().encode(texts, show_progress_bar=True)
                if cache_file:
                    np.save(cache_file, emb)
            features_list.append(emb)
            
        return np.hstack(features_list) if features_list else np.array([])
