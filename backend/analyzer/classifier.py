import json
import re
import os
 
 
CATEGORIES = {
    "Billing": {
        "keywords": [
            "invoice", "charge", "payment", "refund", "billing", "subscription",
            "plan", "pricing", "cost", "fee", "credit", "debit", "receipt",
            "overcharge", "discount", "coupon", "promo", "renewal", "cancel subscription",
            "upgrade", "downgrade", "trial", "expired", "due", "balance", "tax",
            "wire transfer", "paypal", "stripe", "transaction", "chargeback"
        ],
        "weight": 1.0,
    },
    "Technical": {
        "keywords": [
            "bug", "error", "crash", "issue", "broken", "fix", "not working",
            "slow", "timeout", "latency", "api", "endpoint", "server", "database",
            "deploy", "integration", "ssl", "certificate", "dns", "log", "debug",
            "500", "404", "403", "502", "stack trace", "exception", "memory leak",
            "cpu", "disk", "outage", "downtime", "performance", "load", "connectivity",
            "configuration", "setup", "install", "update", "patch", "version",
            "compatibility", "migrate", "backup", "restore", "sync", "webhook",
            "crashes", "loading", "responsive", "unresponsive", "inaccessible",
            "down", "delays", "page", "pages"
        ],
        "weight": 1.0,
    },
    "Account": {
        "keywords": [
            "account", "login", "password", "reset", "access", "permission",
            "role", "user", "profile", "settings", "two-factor", "2fa", "mfa",
            "authentication", "authorization", "sso", "saml", "oauth", "locked out",
            "deactivate", "reactivate", "delete account", "sign up", "register",
            "invite", "team", "organization", "workspace", "session", "token",
            "email change", "username", "verify", "verification"
        ],
        "weight": 1.0,
    },
    "Feature Request": {
        "keywords": [
            "feature", "request", "suggest", "suggestion", "would be nice",
            "enhancement", "improve", "add", "support for", "wish", "roadmap",
            "planned", "capability", "option", "toggle", "customization",
            "integrate", "integration with", "export", "import", "bulk",
            "automation", "workflow", "template", "dark mode", "mobile app",
            "notification", "alert", "dashboard", "report", "analytics",
            "could you add", "would love", "it would be great", "can we have"
        ],
        "weight": 0.9,
    },
    "Security": {
        "keywords": [
            "hacked", "unauthorized", "fraud", "breach", "security", "compromised",
            "stolen", "phishing", "malicious", "vulnerability", "exploit",
            "ransomware", "malware", "suspicious", "attack", "intrusion",
            "data leak", "credential", "password stolen", "account takeover"
        ],
        "weight": 1.0,
    },
}
 
 
# ---------------------------------------------------------------------------
# Urgency / priority rules
#
# KEY FIX: separated into two layers —
#   1. Explicit urgency terms (user literally says "urgent", "asap", etc.)
#   2. Severity signals (contextual phrases that imply high impact even
#      without the user explicitly asking for urgency)
# ---------------------------------------------------------------------------
 
URGENCY_RULES = [
    {
        "priority": "P0",
        "label": "critical",
        "terms": [
            "production down", "prod down", "site down", "service down",
            "complete outage", "data loss", "data breach", "security breach",
            "all users affected", "cannot process payments", "critical",
            "system down", "total failure", "emergency", "urgent emergency"
        ],
        "boost": 4,
    },
    {
        "priority": "P1",
        "label": "high",
        "terms": [
            "urgent", "asap", "immediately", "right away", "escalate",
            "blocker", "blocking", "showstopper", "major bug", "major issue",
            "many users", "multiple users", "widespread", "high priority",
            "time sensitive", "deadline", "sla", "breach"
        ],
        "boost": 3,
    },
    {
        "priority": "P2",
        "label": "medium",
        "terms": [
            "important", "soon", "affecting", "workaround", "intermittent",
            "intermittently", "sometimes", "partially", "degraded", "slow",
            "laggy", "frustrated", "annoying", "inconvenient", "needs attention",
            "noticeable", "frequent", "repeatedly"
        ],
        "boost": 2,
    },
    {
        "priority": "P3",
        "label": "low",
        "terms": [
            "when you get a chance", "no rush", "low priority", "minor",
            "cosmetic", "nice to have", "just wondering", "curious",
            "question", "fyi", "info", "how do i", "can i"
        ],
        "boost": 1,
    },
]
 
 
# ---------------------------------------------------------------------------
# Severity signals — contextual phrases that IMPLY severity even when the
# user doesn't use explicit urgency language like "urgent" or "asap".
#
# These are matched AFTER category classification so we know the context.
# For example "completely down" in a Technical ticket → P0,
# but "down" alone in a Feature Request ticket → no bump.
# ---------------------------------------------------------------------------
 
SEVERITY_SIGNALS = [
    # P0-level severity (system-wide / total failure)
    {
        "priority": "P0",
        "label": "critical",
        "patterns": [
            "completely down", "totally down", "all services",
            "all services inaccessible", "nothing works", "entire system",
            "everything is down", "can't access anything",
            "all users", "every user", "nobody can",
        ],
        "boost": 4,
    },
    # P1-level severity (significant breakage / blocking)
    {
        "priority": "P1",
        "label": "high",
        "patterns": [
            "blocking", "blocked", "cannot use", "can't use",
            "prevents us", "not functioning", "unusable",
            "crashes", "keeps crashing", "frequent crashes",
            "data corruption", "losing data",
        ],
        "boost": 3,
    },
    # P2-level severity (degraded but not broken)
    {
        "priority": "P2",
        "label": "medium",
        "patterns": [
            "intermittent", "intermittently", "on and off",
            "sometimes fails", "sometimes works",
            "noticeably slow", "noticeable latency",
            "affecting performance", "degraded performance",
            "frequent", "repeatedly", "multiple times",
            "login issues", "login failures", "can't log in",
            "less responsive",
        ],
        "boost": 2,
    },
]
 
 
def _find_matches(text, phrases):
    """Match phrases against the ORIGINAL lowered text (not normalized).
    This preserves multi-word phrases that contain punctuation or hyphens."""
    lower = text.lower()
    return [phrase for phrase in phrases if phrase.lower() in lower]
 
 
class TicketClassifier:
    def __init__(self, config_path: str | None = None):
        pass
 
    # ------------------------------------------------------------------
    # FIX: normalization is now ONLY used for single-word keyword matching
    # Multi-word phrase matching uses the original lowered text so that
    # phrases like "can't log in" or "not working" aren't broken apart.
    # ------------------------------------------------------------------
 
    def _normalize(self, text: str) -> str:
        text = text.lower()
        text = re.sub(r'[^\w\s]', ' ', text)
        text = re.sub(r'\s+', ' ', text).strip()
        return text
 
    def classify(self, message: str) -> dict:
        if not message or not isinstance(message, str) or not message.strip():
            return {
                "category": "Other",
                "priority": "P3",
                "urgency": False,
                "keywords": [],
                "confidence": 0.0,
                "security_escalated": False,
            }
 
        # Use BOTH original-lowered (for multi-word phrases) and
        # normalized (for single-word keywords) to get best coverage
        text_lower = message.lower()
        normalized = self._normalize(message)
 
        # ---- 1. Score each category ----
        scores = {}
        matched_keywords = {}
 
        for cat, data in CATEGORIES.items():
            keywords = data["keywords"]
            weight = data["weight"]
 
            # Match against both forms to catch more hits
            matches_original = set(_find_matches(text_lower, keywords))
            matches_normalized = set(_find_matches(normalized, keywords))
            matches = list(matches_original | matches_normalized)
 
            scores[cat] = len(matches) * weight
            if matches:
                matched_keywords[cat] = matches
 
        # ---- 2. Pick winning category ----
        sorted_cats = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        top_cat, top_score = sorted_cats[0]
        runner_up, runner_up_score = (
            sorted_cats[1] if len(sorted_cats) > 1 else (None, 0)
        )
 
        category = top_cat if top_score > 0 else "Other"
 
        # ---- 3. Detect explicit urgency keywords ----
        max_boost = 0
        priority = "P3"
        priority_label = "low"
        urgency_keywords = []
 
        for rule in URGENCY_RULES:
            hits_orig = _find_matches(text_lower, rule["terms"])
            hits_norm = _find_matches(normalized, rule["terms"])
            hits = list(set(hits_orig + hits_norm))
            if hits:
                urgency_keywords.extend(hits)
                if rule["boost"] > max_boost:
                    max_boost = rule["boost"]
                    priority = rule["priority"]
                    priority_label = rule["label"]
 
        # ---- 4. Detect severity signals (contextual) ----
        # These can ELEVATE priority but never lower it
        severity_hits = []
        for signal in SEVERITY_SIGNALS:
            hits_orig = _find_matches(text_lower, signal["patterns"])
            hits_norm = _find_matches(normalized, signal["patterns"])
            hits = list(set(hits_orig + hits_norm))
            if hits:
                severity_hits.extend(hits)
                if signal["boost"] > max_boost:
                    max_boost = signal["boost"]
                    priority = signal["priority"]
                    priority_label = signal["label"]
 
        # Merge severity hits into urgency keywords for reporting
        all_signal_keywords = list(set(urgency_keywords + severity_hits))
 
        # ---- 5. Downgrade modifiers ----
        # Words like "minor", "slightly", "small" suppress severity bumps.
        # If present, we skip category-aware escalation so the ticket
        # stays at whatever priority the explicit urgency rules assigned.
        downgrade_terms = [
            "minor", "slightly", "small", "tiny", "little",
            "cosmetic", "not urgent", "no rush", "low priority",
            "nice to have", "just wondering",
        ]
        has_downgrade = bool(_find_matches(text_lower, downgrade_terms))
 
        # ---- 6. Category-aware priority adjustments ----
        # Some keywords imply higher severity depending on the category.
        # E.g., "crash" in a Technical ticket is at least P2;
        #       "inaccessible" / "down" in Technical is at least P1.
        # SKIP if downgrade modifiers are present.
        if category == "Technical" and not has_downgrade:
            high_severity_tech = [
                "crash", "crashes", "crashing", "outage", "downtime",
                "inaccessible", "down", "unresponsive", "not working",
                "completely down", "total failure",
            ]
            medium_severity_tech = [
                "slow", "latency", "timeout",
                "intermittent", "degraded", "less responsive",
            ]
            tech_high = _find_matches(text_lower, high_severity_tech)
            tech_med = _find_matches(text_lower, medium_severity_tech)
 
            if tech_high and max_boost < 3:
                # At least P1 for crashes / outages in Technical
                priority = "P1"
                priority_label = "high"
                max_boost = 3
                all_signal_keywords = list(set(all_signal_keywords + tech_high))
            elif tech_med and max_boost < 2:
                # At least P2 for slowness / latency in Technical
                priority = "P2"
                priority_label = "medium"
                max_boost = 2
                all_signal_keywords = list(set(all_signal_keywords + tech_med))
 
        if category == "Account" and not has_downgrade:
            account_high = ["locked out", "can't log in", "login failures",
                            "inaccessible", "unable to access"]
            account_med = ["login issues", "intermittent", "intermittently"]
            acct_high = _find_matches(text_lower, account_high)
            acct_med = _find_matches(text_lower, account_med)
 
            if acct_high and max_boost < 3:
                priority = "P1"
                priority_label = "high"
                max_boost = 3
                all_signal_keywords = list(set(all_signal_keywords + acct_high))
            elif acct_med and max_boost < 2:
                priority = "P2"
                priority_label = "medium"
                max_boost = 2
                all_signal_keywords = list(set(all_signal_keywords + acct_med))
 
        # ---- 7. Urgency flag ----
        urgency = max_boost >= 2  # P0, P1, or P2 = urgent
 
        # ---- 7. Security escalation ----
        security_escalated = category == "Security" and any(
            kw in normalized
            for kw in [
                "hacked", "breach", "unauthorized", "fraud",
                "compromised", "stolen",
            ]
        )
        if security_escalated:
            priority = "P0"
            urgency = True
 
        # ---- 8. Category override for system-wide outage ----
        # If the ticket talks about "all services down" / "completely down"
        # but was classified as Account (because "access" or "services"
        # matched), override to Technical.
        outage_phrases = [
            "completely down", "all services", "system down",
            "total failure", "everything is down", "site down",
            "service down", "inaccessible",
        ]
        outage_hits = _find_matches(text_lower, outage_phrases)
        if outage_hits and category not in ("Technical", "Security"):
            # Check if Technical had any score at all
            if scores.get("Technical", 0) > 0 or any(
                kw in text_lower for kw in ["down", "outage", "inaccessible", "crash"]
            ):
                category = "Technical"
                all_signal_keywords = list(set(all_signal_keywords + outage_hits))
 
        # ---- 9. Confidence score (0 – 1) ----
        keyword_count = top_score
        margin = top_score - runner_up_score
        word_count = len(message.split())
 
        confidence = 0.0
        if top_score > 0:
            density = min(keyword_count / max(word_count, 1), 0.5)
            margin_factor = min(margin / 3, 1)
            urgency_clarity = 0.1 if all_signal_keywords else 0
            # Bonus for higher match counts
            match_bonus = min(top_score * 0.05, 0.15)
            confidence = min(
                0.3 + density * 0.4 + margin_factor * 0.3 + urgency_clarity + match_bonus,
                1.0,
            )
        elif category == "Other" and max_boost >= 2:
            # Even if no category keywords matched, if we detected severity
            # signals, give a small base confidence
            confidence = 0.3
 
        confidence = round(confidence * 100) / 100
 
        # ---- 10. Collect final keywords ----
        final_keywords = matched_keywords.get(category, [])
        if security_escalated:
            final_keywords = list(set(final_keywords + ["security", "breach"]))
 
        return {
            "category": category,
            "priority": priority,
            "urgency": urgency,
            "keywords": final_keywords[:10],
            "confidence": confidence,
            "security_escalated": security_escalated,
        }
 
 
# ---------------------------------------------------------------------------
# Smoke test
# ---------------------------------------------------------------------------
 
if __name__ == "__main__":
    clf = TicketClassifier()
 
    # Original test tickets
    tickets = [
        "Our production site is completely down! All customers are seeing 500 errors. This is a critical emergency — please fix ASAP!",
        "Hi, I was charged twice for my subscription last month. Can I get a refund for the duplicate payment?",
        "I can't log in to my account. I've tried resetting my password three times and the verification email never arrives.",
        "It would be great if you could add dark mode to the dashboard. Also, an option to export reports as CSV would be really useful.",
        "Just wondering how your API rate limits work. No rush, just curious for future planning.",
        "The webhook integration is throwing intermittent 502 errors when we push to staging. It's affecting our CI pipeline.",
        "Hello, I'd like to know your office address for sending documents.",
    ]
 
    # Problem tickets from the report
    report_tickets = [
        ("ID 117", "Application completely down, all services inaccessible."),
        ("ID 118", "Frequent crashes during core application workflows."),
        ("ID 119", "Noticeable latency affecting performance during usage."),
        ("ID 120", "Minor delays observed in loading certain pages."),
        ("ID 121", "Interface slightly less responsive during normal usage."),
        ("ID 122", "Unable to access account due to login failures."),
        ("ID 123", "Users intermittently facing login issues across sessions."),
        ("ID 127", "Missing export feature blocking critical operational workflow."),
        ("ID 112", "Duplicate charges appearing across multiple transactions."),
        ("ID 113", "Invoice shows incorrect charges for current plan."),
    ]
 
    print("=" * 70)
    print("  ORIGINAL TEST TICKETS")
    print("=" * 70)
 
    for t in tickets:
        result = clf.classify(t)
        print(f"\nTICKET: {t[:90]}{'...' if len(t) > 90 else ''}")
        print(json.dumps(result, indent=2))
 
    print("\n\n")
    print("=" * 70)
    print("  PROBLEM TICKETS FROM REPORT (before → after)")
    print("=" * 70)
 
    expected = {
        "ID 117": {"cat": "Technical", "pri": "P0"},
        "ID 118": {"cat": "Technical", "pri": "P1"},
        "ID 119": {"cat": "Technical", "pri": "P2"},
        "ID 120": {"cat": "Technical", "pri": "P3"},
        "ID 121": {"cat": "Technical", "pri": "P2"},
        "ID 122": {"cat": "Account",   "pri": "P1"},
        "ID 123": {"cat": "Account",   "pri": "P2"},
        "ID 127": {"cat": "Feature Request", "pri": "P0"},
    }
 
    for label, t in report_tickets:
        result = clf.classify(t)
        exp = expected.get(label)
        status = ""
        if exp:
            cat_ok = "✓" if result["category"] == exp["cat"] else "✗"
            pri_ok = "✓" if result["priority"] == exp["pri"] else "✗"
            status = f"  [cat {cat_ok}  pri {pri_ok}]"
 
        print(f"\n{label}: {t}")
        print(f"  → {result['category']} | {result['priority']} | "
              f"urgent={result['urgency']} | conf={result['confidence']}{status}")
        print(f"    keywords: {result['keywords'][:5]}")