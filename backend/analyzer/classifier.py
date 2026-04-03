import json
import re
import os

class TicketClassifier:
    def __init__(self, config_path: str | None = None):
        if config_path is None:
            config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config', 'keywords.json')
            config_path = os.path.abspath(config_path)
        else:
            config_path = os.path.abspath(config_path)
        
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        self.categories = self.config['categories']
        self.priority_signals = self.config['priority_signals']
        self.urgency_keywords = self.config['urgency_keywords']
        self.security_escalation_triggers = self.config['security_escalation_triggers']
    
    def _normalize(self, text: str) -> str:
        text = text.lower()
        text = re.sub(r'[^\w\s]', '', text)
        return text
    
    def _find_matches(self, normalized_text: str, keywords: list) -> list:
        matches = []
        for keyword in keywords:
            if keyword in normalized_text:
                matches.append(keyword)
        return matches
    
    def classify(self, message: str) -> dict:
        normalized = self._normalize(message)
        
        category_matches = {}
        for category, keywords in self.categories.items():
            matches = self._find_matches(normalized, keywords)
            category_matches[category] = len(matches)
        
        max_matches = max(category_matches.values())
        if max_matches == 0:
            category = "Other"
        else:
            candidates = [cat for cat, count in category_matches.items() if count == max_matches]
            category = candidates[0]
        
        priority_score = 0
        matched_keywords = []
        
        for level, signal_config in self.priority_signals.items():
            weight = signal_config['weight']
            keywords = signal_config['keywords']
            matches = self._find_matches(normalized, keywords)
            priority_score += len(matches) * weight
            matched_keywords.extend(matches)
        
        if priority_score >= 6:
            priority = "P0"
        elif priority_score >= 3:
            priority = "P1"
        elif priority_score >= 1:
            priority = "P2"
        else:
            priority = "P3"
        
        urgency = any(keyword in normalized for keyword in self.urgency_keywords)
        
        all_category_keywords = self.categories.get(category, [])
        category_matches_list = self._find_matches(normalized, all_category_keywords)
        matched_keywords.extend(category_matches_list)
        
        total_matches = len(set(matched_keywords))
        confidence = min(total_matches / 5.0, 1.0)
        
        keywords = list(set(matched_keywords))
        
        security_escalated = False
        if category == "Security":
            escalations = self._find_matches(normalized, self.security_escalation_triggers)
            if escalations:
                security_escalated = True
                priority = "P0"
                urgency = True
        
        return {
            "category": category,
            "priority": priority,
            "urgency": urgency,
            "keywords": keywords,
            "confidence": round(confidence, 2),
            "security_escalated": security_escalated
        }


if __name__ == "__main__":
    classifier = TicketClassifier()
    result = classifier.classify("I need help with my invoice and payment")
    print(result)