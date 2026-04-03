import unittest
import os
import json
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analyzer.classifier import TicketClassifier

class TestTicketClassifier(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        config_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'config', 'keywords.json')
        cls.classifier = TicketClassifier(config_path)
    
    def test_billing_keywords_returns_category_billing(self):
        result = self.classifier.classify("I was charged twice on my invoice and need a refund")
        self.assertEqual(result['category'], "Billing")
    
    def test_server_down_returns_p0(self):
        result = self.classifier.classify("The server is down and we have an outage")
        self.assertEqual(result['priority'], "P0")
    
    def test_account_hacked_returns_security_p0_escalated(self):
        result = self.classifier.classify("My account was hacked and someone compromised it")
        self.assertEqual(result['category'], "Security")
        self.assertEqual(result['priority'], "P0")
        self.assertTrue(result['security_escalated'])
    
    def test_asap_returns_urgency_true(self):
        result = self.classifier.classify("Please fix this ASAP, it's urgent")
        self.assertTrue(result['urgency'])
    
    def test_no_keyword_matches_returns_confidence_zero(self):
        result = self.classifier.classify("Hello, how are you today?")
        self.assertEqual(result['confidence'], 0.0)
    
    def test_technical_keywords_return_category_technical(self):
        result = self.classifier.classify("I found a bug in the system and it crashes")
        self.assertEqual(result['category'], "Technical")
    
    def test_account_keywords_return_category_account(self):
        result = self.classifier.classify("I cannot login to my account, password reset please")
        self.assertEqual(result['category'], "Account")
    
    def test_feature_request_keywords_returns_category_feature_request(self):
        result = self.classifier.classify("I would be great if you could add this feature")
        self.assertEqual(result['category'], "Feature Request")
    
    def test_emergency_returns_priority_p0(self):
        result = self.classifier.classify("This is a critical emergency, the system is not working")
        self.assertEqual(result['priority'], "P0")
    
    def test_security_breach_forces_p0(self):
        result = self.classifier.classify("I think there was a data breach")
        self.assertEqual(result['category'], "Security")
        self.assertEqual(result['priority'], "P0")
        self.assertTrue(result['security_escalated'])


if __name__ == '__main__':
    unittest.main()