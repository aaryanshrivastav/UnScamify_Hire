import re
from typing import List, Set
from .schemas import ExtractedEntity, EntityType, EntityCollection

class EntityExtractor:
    """
    Extracts and normalizes entities from multiple sources of a job posting.
    """
    
    def __init__(self):
        # Regex Patterns
        self.email_pattern = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
        # Phone: Matches various formats, including international
        self.phone_pattern = re.compile(r'(\+?\d[\d\-\.\(\)\s]{8,}\d)')
        # Domain: Simple extraction from text
        self.domain_pattern = re.compile(r'\b(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z0-9][a-z0-9-]{0,61}[a-z0-9]\b')

    def normalize_email(self, email: str) -> str:
        return email.strip().lower()

    def normalize_phone(self, phone: str) -> str:
        # Strip all non-digit characters except maybe a leading '+'
        is_intl = phone.startswith('+')
        digits = re.sub(r'\D', '', phone)
        return f"+{digits}" if is_intl else digits

    def normalize_domain(self, domain: str) -> str:
        domain = domain.strip().lower()
        if domain.startswith('www.'):
            domain = domain[4:]
        return domain

    def normalize_company(self, name: str) -> str:
        # Lowercase, strip suffixes (ordered by complexity)
        name = name.lower().strip()
        # Remove punctuation at end before suffixes
        name = re.sub(r'[\.,]+$', '', name)
        
        suffixes = [
            r'\spvt\.?\s?ltd\.?$', 
            r'\sltd\.?$', 
            r'\sinc\.?$', 
            r'\sllc\.?$', 
            r'\scorp\.?$', 
            r'\scorporation$'
        ]
        for suffix in suffixes:
            name = re.sub(suffix, '', name)
        
        # Final cleanup of any trailing dots
        return re.sub(r'[\.,]+$', '', name).strip()

    def extract_from_text(self, text: str, source: str) -> List[ExtractedEntity]:
        if not text:
            return []
            
        entities = []
        
        # Emails
        for match in self.email_pattern.finditer(text):
            raw = match.group()
            entities.append(ExtractedEntity(
                type=EntityType.EMAIL,
                value=self.normalize_email(raw),
                raw_value=raw,
                source=source
            ))
            
        # Phones
        for match in self.phone_pattern.finditer(text):
            raw = match.group()
            # Basic validation: ensure it has enough digits
            clean = self.normalize_phone(raw)
            if len(clean) >= 7:
                entities.append(ExtractedEntity(
                    type=EntityType.PHONE,
                    value=clean,
                    raw_value=raw,
                    source=source
                ))
                
        # Domains
        for match in self.domain_pattern.finditer(text):
            raw = match.group()
            # Avoid matching emails as domains
            if "@" in text[max(0, match.start()-1):match.end()]:
                continue
            entities.append(ExtractedEntity(
                type=EntityType.DOMAIN,
                value=self.normalize_domain(raw),
                raw_value=raw,
                source=source
            ))
            
        return entities

    def extract_all(self, 
                   user_text: str = "", 
                   ocr_text: str = "", 
                   company_name: str = "", 
                   urls: List[str] = None) -> EntityCollection:
        
        all_entities = []
        seen_pairs: Set[tuple] = set() # (type, normalized_value) to avoid exact dupes
        
        # 1. Text-based extraction
        all_entities.extend(self.extract_from_text(user_text, "user_input"))
        all_entities.extend(self.extract_from_text(ocr_text, "ocr_output"))
        
        # 2. Company normalization
        if company_name:
            norm_company = self.normalize_company(company_name)
            all_entities.append(ExtractedEntity(
                type=EntityType.COMPANY,
                value=norm_company,
                raw_value=company_name,
                source="metadata"
            ))
            
        # 3. URL-based domain extraction
        if urls:
            for url in urls:
                # Extract netloc if possible, or use domain pattern
                match = self.domain_pattern.search(url)
                if match:
                    raw = match.group()
                    all_entities.append(ExtractedEntity(
                        type=EntityType.DOMAIN,
                        value=self.normalize_domain(raw),
                        raw_value=raw,
                        source="metadata_url"
                    ))

        # 4. Final Deduplication
        unique_entities = []
        for ent in all_entities:
            pair = (ent.type, ent.value)
            if pair not in seen_pairs:
                unique_entities.append(ent)
                seen_pairs.add(pair)
                
        return EntityCollection(entities=unique_entities)
