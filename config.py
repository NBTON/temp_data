"""
Configuration file for Aqar.fm scraper
"""

# Base configuration
BASE_URL = "https://sa.aqar.fm"
TARGET_CITY = "riyadh"
PROPERTY_TYPE = "commercial"

# Search parameters
SEARCH_FILTERS = {
    "city": "الرياض",  # Riyadh in Arabic
    "type": "تجاري",   # Commercial in Arabic
    "purpose": "rent"   # For rent
}

# Scraping settings
SCRAPING_CONFIG = {
    "max_pages": 100,           # Maximum pages to scrape
    "delay_between_requests": 1, # Seconds to wait between requests
    "timeout": 10,              # Request timeout in seconds
    "max_retries": 3,           # Maximum retries for failed requests
    "headless": True,           # Run browser in headless mode
    "max_images_per_property": 10  # Maximum images to save per property
}

# Translation settings
TRANSLATION_CONFIG = {
    "source_language": "ar",    # Arabic
    "target_language": "en",    # English
    "batch_size": 10,          # Number of texts to translate in batch
    "enable_translation": True  # Enable/disable translation
}

# Output settings
OUTPUT_CONFIG = {
    "save_json": True,
    "save_csv": True,
    "save_excel": True,
    "include_images": True,
    "include_original_arabic": True
}

# CSS Selectors (may need adjustment based on actual site structure)
SELECTORS = {
    "property_links": [
        "a[href*='/property/']",
        ".property-card a",
        ".listing-item a"
    ],
    "title": [
        "h1",
        ".property-title",
        ".listing-title",
        "[class*='title']"
    ],
    "price": [
        ".price",
        ".property-price",
        "[class*='price']",
        ".cost"
    ],
    "location": [
        ".location",
        ".address",
        ".property-location",
        "[class*='location']"
    ],
    "area": [
        ".area",
        ".size",
        "[class*='area']",
        "[class*='size']"
    ],
    "description": [
        ".description",
        ".property-description",
        ".details",
        "[class*='description']"
    ],
    "amenities": [
        ".amenity",
        ".feature",
        ".amenities li",
        "[class*='amenity']",
        "[class*='feature']"
    ],
    "contact": [
        ".phone",
        ".contact",
        "a[href^='tel:']",
        "[class*='phone']"
    ],
    "images": [
        ".property-images img",
        ".gallery img",
        ".photos img",
        "img[src*='property']"
    ],
    "next_page": [
        "a[aria-label='Next']",
        ".pagination-next",
        ".next-page",
        ".pager-next"
    ]
}

# Keywords for property classification
PROPERTY_TYPE_KEYWORDS = {
    "office": ["مكتب", "مكاتب", "office"],
    "shop": ["محل", "متجر", "shop", "store"],
    "warehouse": ["مستودع", "warehouse"],
    "showroom": ["معرض", "showroom"],
    "restaurant": ["مطعم", "restaurant"],
    "clinic": ["عيادة", "clinic"],
    "factory": ["مصنع", "factory"]
}

# Location keywords for Riyadh neighborhoods
RIYADH_NEIGHBORHOODS = [
    "الملز", "العليا", "الروضة", "النرجس", "الياسمين",
    "الربوة", "المروج", "الصحافة", "الورود", "الفلاح",
    "السليمانية", "الملقا", "العقيق", "الندى", "الرمال"
]

# User agents for rotation
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/92.0.4515.107 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
]