"""
Utility functions for the Aqar.fm scraper
"""

import re
import time
import random
import logging
from typing import List, Dict, Optional, Union
from urllib.parse import urljoin, urlparse
import requests
from googletrans import Translator


class TextProcessor:
    """Text processing utilities"""
    
    @staticmethod
    def clean_text(text: str) -> str:
        """Clean and normalize text"""
        if not text:
            return ""
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text.strip())
        
        # Remove special characters but keep Arabic and English
        text = re.sub(r'[^\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFFa-zA-Z0-9\s\.,\-\(\)\/]', '', text)
        
        return text.strip()
    
    @staticmethod
    def extract_numbers(text: str) -> List[str]:
        """Extract all numbers from text"""
        if not text:
            return []
        return re.findall(r'\d+(?:,\d+)*(?:\.\d+)?', text)
    
    @staticmethod
    def is_arabic(text: str) -> bool:
        """Check if text contains Arabic characters"""
        if not text:
            return False
        arabic_pattern = re.compile(r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]')
        return bool(arabic_pattern.search(text))
    
    @staticmethod
    def extract_phone_numbers(text: str) -> List[str]:
        """Extract phone numbers from text"""
        if not text:
            return []
        
        # Saudi phone number patterns
        patterns = [
            r'\+966\s*\d{2}\s*\d{3}\s*\d{4}',  # +966 XX XXX XXXX
            r'966\s*\d{2}\s*\d{3}\s*\d{4}',    # 966 XX XXX XXXX
            r'05\d{8}',                         # 05XXXXXXXX
            r'05\d{1}\s*\d{3}\s*\d{4}',       # 05X XXX XXXX
        ]
        
        phones = []
        for pattern in patterns:
            matches = re.findall(pattern, text)
            phones.extend(matches)
        
        return list(set(phones))  # Remove duplicates


class PriceExtractor:
    """Price extraction and normalization utilities"""
    
    @staticmethod
    def extract_price_info(text: str) -> Dict[str, Union[str, int, float]]:
        """Extract comprehensive price information"""
        if not text:
            return {
                "original": "",
                "amount": 0,
                "currency": "SAR",
                "period": "",
                "formatted": ""
            }
        
        text = TextProcessor.clean_text(text)
        
        # Extract numeric amount
        numbers = TextProcessor.extract_numbers(text)
        amount = 0
        if numbers:
            # Take the largest number as the main price
            amount_str = max(numbers, key=lambda x: int(x.replace(',', '')))
            amount = int(amount_str.replace(',', ''))
        
        # Determine currency
        currency = "SAR"  # Default for Saudi Arabia
        if "ريال" in text or "SAR" in text:
            currency = "SAR"
        elif "دولار" in text or "USD" in text or "$" in text:
            currency = "USD"
        
        # Determine period
        period = ""
        period_keywords = {
            "monthly": ["شهر", "شهري", "شهرياً", "month", "monthly"],
            "yearly": ["سنة", "سنوي", "سنوياً", "year", "yearly", "annual"],
            "daily": ["يوم", "يومي", "يومياً", "day", "daily"],
            "weekly": ["أسبوع", "أسبوعي", "week", "weekly"]
        }
        
        for period_type, keywords in period_keywords.items():
            if any(keyword in text for keyword in keywords):
                period = period_type
                break
        
        # Format the price
        formatted = f"{amount:,} {currency}"
        if period:
            formatted += f" ({period})"
        
        return {
            "original": text,
            "amount": amount,
            "currency": currency,
            "period": period,
            "formatted": formatted
        }


class AreaExtractor:
    """Area/size extraction utilities"""
    
    @staticmethod
    def extract_area_info(text: str) -> Dict[str, Union[str, float]]:
        """Extract area information with unit conversion"""
        if not text:
            return {
                "original": "",
                "value": 0,
                "unit": "sqm",
                "formatted": ""
            }
        
        text = TextProcessor.clean_text(text)
        
        # Extract numeric value
        numbers = TextProcessor.extract_numbers(text)
        value = 0
        if numbers:
            value_str = numbers[0]  # Take first number
            value = float(value_str.replace(',', ''))
        
        # Determine unit
        unit = "sqm"  # Default to square meters
        unit_keywords = {
            "sqm": ["متر", "م²", "sqm", "square meter"],
            "sqft": ["قدم", "ft²", "sqft", "square feet"],
            "hectare": ["هكتار", "hectare"],
            "acre": ["فدان", "acre"]
        }
        
        for unit_type, keywords in unit_keywords.items():
            if any(keyword in text for keyword in keywords):
                unit = unit_type
                break
        
        # Format the area
        formatted = f"{value:,.1f} {unit}"
        
        return {
            "original": text,
            "value": value,
            "unit": unit,
            "formatted": formatted
        }


class LocationProcessor:
    """Location processing utilities"""
    
    @staticmethod
    def extract_location_components(text: str) -> Dict[str, str]:
        """Extract location components (city, neighborhood, etc.)"""
        if not text:
            return {
                "full_address": "",
                "city": "",
                "neighborhood": "",
                "district": "",
                "street": ""
            }
        
        text = TextProcessor.clean_text(text)
        
        # Common Riyadh neighborhoods
        riyadh_neighborhoods = [
            "الملز", "العليا", "الروضة", "النرجس", "الياسمين",
            "الربوة", "المروج", "الصحافة", "الورود", "الفلاح",
            "السليمانية", "الملقا", "العقيق", "الندى", "الرمال",
            "الحمراء", "البديعة", "الشفا", "الخزامى", "الغدير"
        ]
        
        city = ""
        neighborhood = ""
        
        # Check for Riyadh
        if any(keyword in text for keyword in ["الرياض", "riyadh", "Riyadh"]):
            city = "الرياض"
        
        # Find neighborhood
        for hood in riyadh_neighborhoods:
            if hood in text:
                neighborhood = hood
                break
        
        return {
            "full_address": text,
            "city": city,
            "neighborhood": neighborhood,
            "district": "",
            "street": ""
        }


class TranslationHelper:
    """Translation utilities with caching and error handling"""
    
    def __init__(self):
        self.translator = Translator()
        self.cache = {}
        self.logger = logging.getLogger(__name__)
    
    def translate_text(self, text: str, src: str = 'ar', dest: str = 'en') -> str:
        """Translate text with caching"""
        if not text or not text.strip():
            return ""
        
        # Check cache first
        cache_key = f"{src}_{dest}_{text[:50]}"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        try:
            # Clean the text
            clean_text = TextProcessor.clean_text(text)
            
            # Skip if already in target language (basic check)
            if dest == 'en' and not TextProcessor.is_arabic(clean_text):
                return clean_text
            
            # Translate
            result = self.translator.translate(clean_text, src=src, dest=dest)
            translated = result.text
            
            # Cache the result
            self.cache[cache_key] = translated
            
            return translated
            
        except Exception as e:
            self.logger.warning(f"Translation failed for '{text[:50]}...': {e}")
            return text
    
    def translate_list(self, texts: List[str], src: str = 'ar', dest: str = 'en') -> List[str]:
        """Translate a list of texts"""
        return [self.translate_text(text, src, dest) for text in texts]


class RateLimiter:
    """Rate limiting utility"""
    
    def __init__(self, min_delay: float = 1.0, max_delay: float = 3.0):
        self.min_delay = min_delay
        self.max_delay = max_delay
        self.last_request_time = 0
    
    def wait(self):
        """Wait appropriate amount of time before next request"""
        current_time = time.time()
        elapsed = current_time - self.last_request_time
        
        # Random delay between min and max
        delay = random.uniform(self.min_delay, self.max_delay)
        
        if elapsed < delay:
            sleep_time = delay - elapsed
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()


class URLValidator:
    """URL validation and processing utilities"""
    
    @staticmethod
    def is_valid_url(url: str) -> bool:
        """Check if URL is valid"""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except:
            return False
    
    @staticmethod
    def normalize_url(url: str, base_url: str = "") -> str:
        """Normalize and complete URL"""
        if not url:
            return ""
        
        # If it's already a complete URL
        if url.startswith(('http://', 'https://')):
            return url
        
        # If it's a relative URL and we have a base
        if base_url:
            return urljoin(base_url, url)
        
        return url
    
    @staticmethod
    def extract_domain(url: str) -> str:
        """Extract domain from URL"""
        try:
            parsed = urlparse(url)
            return parsed.netloc
        except:
            return ""


class DataValidator:
    """Data validation utilities"""
    
    @staticmethod
    def validate_property_data(data: Dict) -> Dict[str, List[str]]:
        """Validate property data and return validation errors"""
        errors = {
            "missing_required": [],
            "invalid_format": [],
            "warnings": []
        }
        
        # Required fields
        required_fields = ["title_arabic", "location_arabic", "price"]
        for field in required_fields:
            if not data.get(field):
                errors["missing_required"].append(field)
        
        # Validate price
        price_data = data.get("price", {})
        if isinstance(price_data, dict):
            if not price_data.get("amount") or price_data.get("amount") == 0:
                errors["warnings"].append("Price amount is missing or zero")
        
        # Validate area
        area_data = data.get("area", {})
        if isinstance(area_data, dict):
            if not area_data.get("value") or area_data.get("value") == 0:
                errors["warnings"].append("Area value is missing or zero")
        
        # Validate URL
        url = data.get("url", "")
        if url and not URLValidator.is_valid_url(url):
            errors["invalid_format"].append("url")
        
        return errors
    
    @staticmethod
    def clean_property_data(data: Dict) -> Dict:
        """Clean and normalize property data"""
        cleaned = data.copy()
        
        # Clean text fields
        text_fields = [
            "title_arabic", "title_english", "description_arabic", 
            "description_english", "location_arabic", "location_english"
        ]
        
        for field in text_fields:
            if field in cleaned and cleaned[field]:
                cleaned[field] = TextProcessor.clean_text(cleaned[field])
        
        # Clean lists
        list_fields = ["amenities_arabic", "amenities_english", "images"]
        for field in list_fields:
            if field in cleaned and isinstance(cleaned[field], list):
                cleaned[field] = [item for item in cleaned[field] if item and item.strip()]
        
        return cleaned