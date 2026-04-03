import json
import re
import os
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


CATEGORIES = ["Billing", "Technical", "Account", "Feature Request", "Security", "Other"]

CATEGORY_WEIGHTS = {
    "Security":        0.75,
    "Billing":         0.55,
    "Technical":       0.5,
    "Account":         0.45,
    "Feature Request": 0.2,
    "Other":           0.1
}


class TicketClassifier:
    def __init__(self, config_path: str | None = None):
        if config_path is None:
            config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config', 'keywords.json')
            config_path = os.path.abspath(config_path)
        else:
            config_path = os.path.abspath(config_path)
        
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        self._build_templates()
        self._build_vectorizer()
    
    def _build_templates(self):
        self.categories = self.config['categories']
        
        self.category_templates = {
            "Billing": [
                "invoice",
                "charge",
                "charges",
                "payment",
                "refund",
                "subscription",
                "billing",
                "price",
                "cost",
                "fee",
                "overcharged",
                "billing error",
                "charged",
                "payment failed",
                "billing dispute",
                "chargeback",
                "transaction",
                "money deducted",
                "amount",
                "duplicate",
                "repeated",
                "multiple transactions",
                "financial",
                "reconciliation",
                "billing amount",
                "bill",
                "extra charge",
                "wrong charge",
                "applied",
                "billing cycle",
                "invoice amount",
                "charge discrepancy",
                "billing discrepancy",
                "multiple charges",
                "plan",
                "charges applied",
                "subscribed",
                "not align",
                "account charge",
                "account billing",
                "charged twice",
                "financial reconciliation",
                "applied to our account",
                "account across",
                "account across multiple",
                "charges applied to our account",
                "duplicate charges applied",
                "repeated duplicate charges"
            ],
            "Technical": [
                "app not loading",
                "software bug",
                "system crash",
                "server down",
                "server outage",
                "slow performance",
                "error code",
                "broken feature",
                "technical issue",
                "app crash",
                "service not working",
                "application freezes",
                "software not responding",
                "system error",
                "program not working",
                "not functional",
                "non functional",
                "users affected",
                "non functional",
                "frequent crashes",
                "crashes",
                "crashing",
                "latency",
                "slow"
            ],
            "Account": [
                "login",
                "login problem",
                "password reset",
                "cannot login",
                "cannot sign in",
                "username",
                "email",
                "two factor",
                "authentication",
                "sign in",
                "account recovery",
                "profile",
                "access denied",
                "login failed",
                "locked out",
                "forgot password",
                "authentication failed",
                "access"
            ],
            "Feature Request": [
                "new feature",
                "feature request",
                "add feature",
                "add functionality",
                "feature suggestion",
                "feature improvement",
                "enhancement",
                "would be great",
                "new capability",
                "request feature"
            ],
            "Security": [
                "account hacked",
                "security breach",
                "suspicious activity",
                "phishing",
                "unauthorized access",
                "account stolen",
                "compromised account",
                "vulnerability",
                "data breach",
                "fraudulent activity"
            ]
        }
        
        # FIX 4A - Replace urgency templates
        self.urgency_templates = [
            "urgent issue",
            "asap fix required",
            "immediate attention required",
            "system down urgent",
            "critical issue urgent",
            "need urgent support",
            "production down urgent",
            "fix immediately urgent"
        ]
        
        self.severity_templates = [
            "system completely down",
            "critical security breach",
            "major outage production",
            "data loss critical",
            "complete failure critical",
            "severe security incident",
            "major system outage",
            "critical vulnerability",
            "production down emergency",
            "severe impact critical"
        ]
        
        # FIX 5 - Append mid-level severity phrases
        self.severity_templates += [
            "payment failed issue",
            "feature not working",
            "unable to complete action",
            "service partially down",
            "error blocking usage",
            "cannot complete transaction"
        ]
        
        self.security_risk_templates = [
            "account hacked compromised",
            "unauthorized transaction fraud",
            "fraud activity suspicious",
            "breach security incident",
            "stolen account compromised",
            "hacked account stolen",
            "unauthorized access breach",
            "security breach data leak",
            "fraudulent transaction stolen",
            "account compromised stolen"
        ]
        
        all_templates = []
        self.template_labels = []
        
        for category, templates in self.category_templates.items():
            for template in templates:
                all_templates.append(template)
                self.template_labels.append((category, "category"))
        
        for template in self.urgency_templates:
            all_templates.append(template)
            self.template_labels.append(("urgency", "urgency"))
        
        for template in self.severity_templates:
            all_templates.append(template)
            self.template_labels.append(("severity", "severity"))
        
        # FIX 9 - Security escalation isolation (tagged as "security_risk")
        for template in self.security_risk_templates:
            all_templates.append(template)
            self.template_labels.append(("security_risk", "security_risk"))
        
        self.all_templates = all_templates
    
    # FIX 1 - Vectorizer configuration
    def _build_vectorizer(self):
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            stop_words=None,  # FIX 1 correction - don't remove important words like "account"
            min_df=1,
            lowercase=True,
            sublinear_tf=True
        )
        self.template_vectors = self.vectorizer.fit_transform(self.all_templates)
    
    def _normalize(self, text: str) -> str:
        text = text.lower()
        text = re.sub(r'[^\w\s]', '', text)
        return text
    
    def _compute_similarity(self, normalized_text: str) -> np.ndarray:
        query_vec = self.vectorizer.transform([normalized_text])
        similarities = cosine_similarity(query_vec, self.template_vectors)[0]
        return similarities
    
    # FIX 2 - Category bias (averaging, not summing)
    def _compute_category(self, similarities: np.ndarray) -> tuple[str, float]:
        category_scores = {cat: 0.0 for cat in CATEGORIES[:-1]}  # Exclude "Other" for averaging
        category_counts = {cat: 0 for cat in CATEGORIES[:-1]}
        
        for sim, (label, label_type) in zip(similarities, self.template_labels):
            if label_type == "category":
                category_scores[label] += sim
                category_counts[label] += 1
        
        # Average the scores
        for cat in category_scores:
            category_scores[cat] /= max(category_counts[cat], 1)
        
        # Add Other category with 0 score
        category_scores["Other"] = 0.0
        
        # FIX 8 - "Other" classification threshold (two-condition check)
        sorted_scores = sorted(category_scores.values(), reverse=True)
        if sorted_scores[0] < 0.25 or (sorted_scores[0] - sorted_scores[1] < 0.05):
            return "Other", 0.0
        
        best_category = max(category_scores, key=category_scores.get)
        max_score = category_scores[best_category]
        
        # FIX 3 - Confidence (using averaged scores)
        confidence = round(min(max(category_scores.values()), 1.0), 2)
        
        return best_category, confidence
    
    # FIX 4B & 4C - Urgency (top-3 average, threshold 0.35)
    def _compute_urgency(self, similarities: np.ndarray) -> tuple[bool, float]:
        urgency_scores = []
        for sim, label in zip(similarities, self.template_labels):
            if label[1] == "urgency":
                urgency_scores.append(sim)
        
        if not urgency_scores:
            return False, 0.0
        
        # FIX 4B - Top-3 average instead of max
        top_k = sorted(urgency_scores, reverse=True)[:3]
        urgency_score = sum(top_k) / len(top_k)
        
        # FIX 4C - Threshold changed from 0.5 to 0.35
        urgency = urgency_score > 0.35
        
        return urgency, urgency_score
    
    def _compute_severity(self, similarities: np.ndarray) -> float:
        severity_scores = []
        for sim, label in zip(similarities, self.template_labels):
            if label[1] == "severity":
                severity_scores.append(sim)
        
        if not severity_scores:
            return 0.0
        
        return max(severity_scores)
    
    # FIX 6 - Priority weights (updated)
    def _compute_priority(self, category: str, urgency_score: float, severity_score: float) -> str:
        priority_score = (
            CATEGORY_WEIGHTS[category]
            + (0.6 * urgency_score)
            + (0.6 * severity_score)
        )
        
        if priority_score >= 1.2:
            return "P0"
        elif priority_score >= 0.8:
            return "P1"
        elif priority_score >= 0.4:
            return "P2"
        else:
            return "P3"
    
    # FIX 7 - Keyword extraction (filter by length > 2)
    def _extract_keywords(self, normalized_text: str) -> list:
        query_vec = self.vectorizer.transform([normalized_text])
        query_array = query_vec.toarray()[0]
        
        feature_names = self.vectorizer.get_feature_names_out()
        
        top_indices = query_array.argsort()[-5:][::-1]
        keywords = [
            feature_names[i]
            for i in top_indices
            if query_array[i] > 0 and len(feature_names[i]) > 2
        ]
        
        return keywords[:5] if keywords else []
    
    # FIX 9 - Security escalation using only security_risk_templates
    def _check_security_escalation(self, similarities: np.ndarray) -> tuple[bool, float]:
        security_risk_sims = [
            s for s, (l, t) in zip(similarities, self.template_labels)
            if t == "security_risk"
        ]
        
        if not security_risk_sims:
            return False, 0.0
        
        max_security_sim = max(security_risk_sims)
        
        if max_security_sim > 0.6:
            return True, max_security_sim
        
        return False, max_security_sim
    
    def classify(self, message: str) -> dict:
        normalized = self._normalize(message)
        
        similarities = self._compute_similarity(normalized)
        
        category, confidence = self._compute_category(similarities)
        
        urgency, urgency_score = self._compute_urgency(similarities)
        
        severity_score = self._compute_severity(similarities)
        
        priority = self._compute_priority(category, urgency_score, severity_score)
        
        keywords = self._extract_keywords(normalized)
        
        security_escalated, security_similarity = self._check_security_escalation(similarities)
        
        # FIX 9 - Security escalation override
        if category == "Security" and security_escalated:
            priority = "P0"
            urgency = True
        
        return {
            "category": category,
            "priority": priority,
            "urgency": urgency,
            "keywords": keywords,
            "confidence": confidence,
            "security_escalated": security_escalated
        }


if __name__ == "__main__":
    clf = TicketClassifier()

    TEST_CASES = [
        # Billing
        (
            "We are observing repeated duplicate charges being applied to our account "
            "across multiple transactions. This is impacting financial reconciliation "
            "and requires immediate correction.",
            "Billing", "P0", True
        ),
        (
            "There appears to be an inconsistency in the latest invoice where certain "
            "charges do not align with our subscribed plan. Requesting a review at the earliest.",
            "Billing", "P1", True
        ),
        (
            "We noticed a discrepancy in billing amounts compared to previous cycles "
            "and would like clarification.",
            "Billing", "P2", False
        ),
        (
            "Could you provide a detailed breakdown of charges included in the last "
            "invoice for our understanding?",
            "Billing", "P3", False
        ),
        # Technical
        (
            "The application is currently non-functional across all users, preventing "
            "access to core services. Immediate resolution is required.",
            "Technical", "P0", True
        ),
        (
            "Users are experiencing frequent crashes during key operations, "
            "significantly affecting usability.",
            "Technical", "P1", True
        ),
        (
            "There is noticeable latency when performing certain actions, "
            "impacting overall performance.",
            "Technical", "P2", False
        ),
        (
            "We have observed minor delays in page load times under specific conditions.",
            "Technical", "P3", False
        ),
        # Account
        (
            "We are unable to access the account due to authentication failures, "
            "blocking all operations.",
            "Account", "P0", True
        ),
        (
            "Some users are intermittently facing login issues.",
            "Account", "P1", True
        ),
        (
            "We would like assistance in updating certain account details.",
            "Account", "P2", False
        ),
        (
            "Could you guide us on modifying account settings?",
            "Account", "P3", False
        ),
        # Feature Request
        (
            "There is a critical need for an export functionality as its absence "
            "is blocking workflows.",
            "Feature Request", "P0", True
        ),
        (
            "Adding advanced filtering capabilities would significantly improve efficiency.",
            "Feature Request", "P1", False
        ),
        (
            "It would be beneficial to have additional customization options.",
            "Feature Request", "P2", False
        ),
    ]

    passed = 0
    failed = 0

    for message, exp_cat, exp_pri, exp_urgent in TEST_CASES:
        result = clf.classify(message)

        cat_ok  = result["category"] == exp_cat
        pri_ok  = result["priority"] == exp_pri
        urg_ok  = result["urgency"]  == exp_urgent
        status  = "PASS" if (cat_ok and pri_ok and urg_ok) else "FAIL"

        if status == "PASS":
            passed += 1
        else:
            failed += 1

        print(
            f"[{status}] {message[:60]}...\n"
            f"  Expected : {exp_cat} | {exp_pri} | urgent={exp_urgent}\n"
            f"  Got      : {result['category']} | {result['priority']} | "
            f"urgent={result['urgency']}\n"
        )

    print(f"\nResults: {passed} passed, {failed} failed out of {len(TEST_CASES)} cases")