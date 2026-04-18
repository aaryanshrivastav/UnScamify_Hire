from typing import List, Dict, Any
from app.services.scoring.schemas import ScoringResult, RuleHit
from app.ml.preprocessing.text_preprocessor import TextPreprocessor

class TextRuleEngine:
    """
    Orchestrates deterministic scoring for job titles and descriptions.
    Uses both raw text (for formatting rules) and preprocessed text (for pattern matching).
    """
    
    def __init__(self):
        self.preprocessor = TextPreprocessor()
        
        # Defining keywords based on the stemmer output where applicable
        # Stemmer output: 'urgent', 'immedi', 'now', 'asap'
        self.urgency_keywords = {"urgent", "immedi", "now", "asap", "hurri"}
        
        # Stemmer output: 'daili pay', 'passiv incom', 'crypto', 'bitcoin'
        self.payment_keywords = {"daili pay", "passiv incom", "crypto", "bitcoin", " USDT ", "cash app"}
        
        # Stemmer output: 'whatsapp', 'telegram', 'dm me', 'inbox me'
        self.redirect_keywords = {"whatsapp", "telegram", "dm me", "inbox me"}
        
        # Stemmer output: 'no experi', 'all welcom', 'data entri'
        self.low_bar_keywords = {"no experi", "all welcom", "data entri"}

    def _check_keywords(self, preprocessed_text: str, keywords: set) -> int:
        count = 0
        for kw in keywords:
            if kw in preprocessed_text:
                count += 1
        return count

    def score(self, raw_title: str, raw_description: str) -> ScoringResult:
        if not raw_title and not raw_description:
            return ScoringResult(total_score=0.0, hits=[], confidence=0.0)

        total_score = 0.0
        hits: List[RuleHit] = []
        
        # Combine text for preprocessing
        combined_raw = f"{raw_title} {raw_description}"
        processed = self.preprocessor.preprocess(combined_raw)

        # 1. Formatting Rules (using raw text)
        if raw_title and raw_title.isupper() and len(raw_title) > 5:
            impact = 0.3
            total_score += impact
            hits.append(RuleHit(
                rule_id="ALL_CAPS_TITLE",
                impact=impact,
                description="The job title is written entirely in uppercase letters, which is often used in scam postings to create urgency."
            ))

        # 2. Pattern Matching Rules (using preprocessed text)
        
        # Urgency Spam
        urgency_count = self._check_keywords(processed, self.urgency_keywords)
        if urgency_count > 0:
            impact = min(0.4, 0.2 * urgency_count)
            total_score += impact
            hits.append(RuleHit(
                rule_id="URGENCY_SPAM",
                impact=impact,
                description=f"Found {urgency_count} urgency-related keywords (e.g., immediate, hiring now)."
            ))

        # Payment Bait
        payment_count = self._check_keywords(processed, self.payment_keywords)
        if payment_count > 0:
            impact = 0.4
            total_score += impact
            hits.append(RuleHit(
                rule_id="PAYMENT_BAIT",
                impact=impact,
                description="Contains suspicious payment structures (e.g., daily pay, crypto)."
            ))
            
        # Communication Redirects
        redirect_count = self._check_keywords(processed, self.redirect_keywords)
        if redirect_count > 0:
            impact = 0.6
            total_score += impact
            hits.append(RuleHit(
                rule_id="COMM_REDIRECT",
                impact=impact,
                description="Attempting to move communication off-platform (e.g., Telegram, WhatsApp)."
            ))

        # Low Entry Bar
        low_bar_count = self._check_keywords(processed, self.low_bar_keywords)
        if low_bar_count > 0:
            impact = 0.3
            total_score += impact
            hits.append(RuleHit(
                rule_id="LOW_BAR",
                impact=impact,
                description="Mentions 'no experience needed' or similar low-barrier entry terms common in scams."
            ))
            
        # Excessive Exclamation Marks
        exclamation_count = processed.count("!")
        if exclamation_count > 3:
            impact = 0.2
            total_score += impact
            hits.append(RuleHit(
                rule_id="EXCESSIVE_PUNCTUATION",
                impact=impact,
                description=f"Contains {exclamation_count} exclamation marks, an indicator of hype/spam."
            ))

        normalized_score = min(1.0, total_score)
        
        return ScoringResult(
            total_score=round(normalized_score, 4),
            hits=hits
        )
