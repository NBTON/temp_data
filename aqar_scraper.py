#!/usr/bin/env python3
"""
Aqar.fm Commercial Property Scraper for Riyadh
Scrapes commercial rental properties from https://sa.aqar.fm/
"""

import requests
import time
import json
import csv
import re
import logging
from datetime import datetime
from urllib.parse import urljoin, urlparse
from typing import List, Dict, Optional, Set
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from fake_useragent import UserAgent
# Try to import googletrans, but allow fallback if unavailable
try:
    from googletrans import Translator  # type: ignore
    _HAS_GOOGLETRANS = True
except Exception:
    Translator = None  # type: ignore
    _HAS_GOOGLETRANS = False
from tqdm import tqdm


class AqarScraper:
    """Main scraper class for Aqar.fm commercial properties"""
    
    def __init__(self):
        self.base_url = "https://sa.aqar.fm"
        self.session = requests.Session()
        self.translator = Translator() if _HAS_GOOGLETRANS and Translator is not None else None
        self.ua = UserAgent()
        self.scraped_urls: Set[str] = set()
        self.properties: List[Dict] = []
        # Configurable runtime options
        self.max_pages: int = 50
        self.delay: float = 1.0
        
        # Setup logging
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('aqar_scraper.log'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
        if not _HAS_GOOGLETRANS:
            self.logger.warning("googletrans not available; proceeding without automatic translation.")
        
        # Setup session headers
        self.session.headers.update({
            'User-Agent': self.ua.random,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'ar,en-US;q=0.7,en;q=0.3',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        
    def setup_selenium_driver(self) -> webdriver.Chrome:
        """Setup Selenium Chrome driver with appropriate options"""
        chrome_options = Options()
        chrome_options.add_argument('--headless')
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument(f'--user-agent={self.ua.random}')
        
        driver = webdriver.Chrome(
            service=webdriver.chrome.service.Service(ChromeDriverManager().install()),
            options=chrome_options
        )
        return driver
        
    def translate_text(self, text: str, src='ar', dest='en') -> str:
        """Translate Arabic text to English"""
        if not text or not text.strip():
            return ""
            
        # If translator unavailable, return original text
        if self.translator is None:
            return text
        
        try:
            # Clean the text
            text = re.sub(r'\s+', ' ', text.strip())
            
            # Skip if already in English (basic check)
            if re.match(r'^[a-zA-Z0-9\s\.,\-\(\)]+$', text):
                return text
                
            result = self.translator.translate(text, src=src, dest=dest)
            return result.text
        except Exception as e:
            self.logger.warning(f"Translation failed for text '{text[:50]}...': {e}")
            return text
            
    def extract_price(self, price_text: str) -> Dict[str, str]:
        """Extract and clean price information"""
        if not price_text:
            return {"original": "", "amount": "", "currency": "SAR", "period": ""}
            
        # Remove extra whitespace
        price_text = re.sub(r'\s+', ' ', price_text.strip())
        
        # Extract numeric amount
        amount_match = re.search(r'[\d,]+', price_text)
        amount = amount_match.group() if amount_match else ""
        
        # Determine period (monthly, yearly, etc.)
        period = ""
        if "شهر" in price_text or "شهري" in price_text:
            period = "monthly"
        elif "سنة" in price_text or "سنوي" in price_text:
            period = "yearly"
        elif "يوم" in price_text or "يومي" in price_text:
            period = "daily"
            
        return {
            "original": price_text,
            "amount": amount.replace(",", "") if amount else "",
            "currency": "SAR",
            "period": period
        }
        
    def extract_area(self, area_text: str) -> Dict[str, str]:
        """Extract and clean area information"""
        if not area_text:
            return {"original": "", "value": "", "unit": ""}
            
        area_text = re.sub(r'\s+', ' ', area_text.strip())
        
        # Extract numeric value
        value_match = re.search(r'[\d,\.]+', area_text)
        value = value_match.group() if value_match else ""
        
        # Determine unit
        unit = "sqm"  # Default to square meters
        if "متر" in area_text:
            unit = "sqm"
        elif "قدم" in area_text:
            unit = "sqft"
            
        return {
            "original": area_text,
            "value": value.replace(",", "") if value else "",
            "unit": unit
        }
        
    def _extract_listing_urls_from_html(self, html: str) -> List[str]:
        """Extract potential property detail URLs from page HTML via JSON-LD and anchors"""
        urls: Set[str] = set()
        try:
            soup = BeautifulSoup(html, 'html.parser')
            # 1) JSON-LD ItemList
            for script in soup.find_all('script', type='application/ld+json'):
                try:
                    data = json.loads(script.string or '')
                except Exception:
                    continue
                # Normalize to list
                candidates = []
                if isinstance(data, dict):
                    candidates = [data]
                elif isinstance(data, list):
                    candidates = data
                for item in candidates:
                    if not isinstance(item, dict):
                        continue
                    # ItemList with itemListElement
                    if item.get('@type') == 'ItemList' and 'itemListElement' in item:
                        for elem in item.get('itemListElement', []):
                            # elem could be dict or has 'item'
                            if isinstance(elem, dict):
                                url = elem.get('url') or (elem.get('item') or {}).get('url')
                                if url:
                                    full = urljoin(self.base_url, url)
                                    if urlparse(full).netloc.endswith('aqar.fm'):
                                        urls.add(full)
                    # Sometimes direct 'url'
                    if 'url' in item and isinstance(item['url'], str):
                        full = urljoin(self.base_url, item['url'])
                        if urlparse(full).netloc.endswith('aqar.fm'):
                            urls.add(full)
            # 2) Anchor tags
            for a in soup.find_all('a', href=True):
                href = a['href']
                if href.startswith('#') or href.lower().startswith('javascript:'):
                    continue
                full = urljoin(self.base_url, href)
                parsed = urlparse(full)
                if not parsed.netloc.endswith('aqar.fm'):
                    continue
                # Heuristics: avoid category index pages; prefer deeper paths
                # e.g., path with more than 2 segments
                path_segments = [seg for seg in parsed.path.split('/') if seg]
                if len(path_segments) >= 2:
                    urls.add(full)
        except Exception as e:
            self.logger.debug(f"Failed to parse listing URLs from HTML: {e}")
        return list(urls)
    
    def get_commercial_listings_urls(self, driver: webdriver.Chrome) -> List[str]:
        """Get URLs for commercial property listings in Riyadh (Arabic category pages)"""
        listing_urls: List[str] = []
        seen: Set[str] = set()
        categories = [
            'مكتب-تجاري-للإيجار/الرياض',   # Offices for rent in Riyadh
            'محلات-للإيجار/الرياض',        # Shops/Retail for rent in Riyadh
            'مستودع-للإيجار/الرياض',        # Warehouses for rent in Riyadh
            'معرض-للإيجار/الرياض',          # Showrooms for rent in Riyadh
        ]
    
        try:
            for cat in categories:
                page_num = 1
                while page_num <= self.max_pages:
                    url = f"{self.base_url}/{cat}" + (f"?page={page_num}" if page_num > 1 else "")
                    self.logger.info(f"Navigating to: {url}")
                    driver.get(url)
                    # Wait for page to load some content
                    WebDriverWait(driver, 15).until(EC.presence_of_element_located((By.TAG_NAME, 'body')))
                    time.sleep(self.delay)
    
                    html = driver.page_source
                    page_urls = self._extract_listing_urls_from_html(html)
                    # Filter and deduplicate
                    new_urls = []
                    for u in page_urls:
                        if u in seen:
                            continue
                        # Basic filter: avoid links that point back to category or pagination
                        if any(cat_seg in u for cat_seg in categories):
                            continue
                        # Prefer URLs that are not the homepage and have some depth
                        path = urlparse(u).path
                        segs = [s for s in path.split('/') if s]
                        if len(segs) < 1:
                            continue
                        seen.add(u)
                        new_urls.append(u)
    
                    if not new_urls:
                        self.logger.info(f"No new listings found on page {page_num} for category '{cat}'. Moving on.")
                        break
    
                    listing_urls.extend(new_urls)
                    self.logger.info(f"Found {len(new_urls)} new potential listings on page {page_num} for category '{cat}'.")
    
                    # Next page
                    page_num += 1
        except Exception as e:
            self.logger.error(f"Error getting listing URLs: {e}")
    
        self.logger.info(f"Total unique listings found: {len(listing_urls)}")
        return listing_urls
        
    def scrape_property_details(self, url: str, driver: webdriver.Chrome) -> Optional[Dict]:
        """Scrape detailed information from a single property page"""
        try:
            self.logger.debug(f"Scraping property: {url}")
            driver.get(url)
            
            # Wait for page to load
            WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            soup = BeautifulSoup(driver.page_source, 'html.parser')
            
            property_data = {
                "url": url,
                "scraped_at": datetime.now().isoformat(),
                "title_arabic": "",
                "title_english": "",
                "type_arabic": "",
                "type_english": "",
                "location_arabic": "",
                "location_english": "",
                "neighborhood_arabic": "",
                "neighborhood_english": "",
                "price": {},
                "area": {},
                "rooms": "",
                "floors": "",
                "description_arabic": "",
                "description_english": "",
                "amenities_arabic": [],
                "amenities_english": [],
                "contact_phone": "",
                "contact_name": "",
                "agent_name": "",
                "listing_date": "",
                "expiration_date": "",
                "images": [],
                "furnishing_status": "",
                "lease_terms": "",
                "additional_details": {}
            }
            
            # Extract title
            title_elem = soup.find('h1') or soup.find('.property-title') or soup.find('[class*="title"]')
            if title_elem:
                title_arabic = title_elem.get_text(strip=True)
                property_data["title_arabic"] = title_arabic
                property_data["title_english"] = self.translate_text(title_arabic)
                
            # Extract property type
            type_elem = soup.find('.property-type') or soup.find('[class*="type"]')
            if type_elem:
                type_arabic = type_elem.get_text(strip=True)
                property_data["type_arabic"] = type_arabic
                property_data["type_english"] = self.translate_text(type_arabic)
                
            # Extract location
            location_elem = soup.find('.location') or soup.find('[class*="location"]') or soup.find('.address')
            if location_elem:
                location_arabic = location_elem.get_text(strip=True)
                property_data["location_arabic"] = location_arabic
                property_data["location_english"] = self.translate_text(location_arabic)
                
            # Extract price
            price_elem = soup.find('.price') or soup.find('[class*="price"]')
            if price_elem:
                price_text = price_elem.get_text(strip=True)
                property_data["price"] = self.extract_price(price_text)
                
            # Extract area
            area_elem = soup.find('.area') or soup.find('[class*="area"]') or soup.find('[class*="size"]')
            if area_elem:
                area_text = area_elem.get_text(strip=True)
                property_data["area"] = self.extract_area(area_text)
                
            # Extract description
            desc_elem = soup.find('.description') or soup.find('[class*="description"]') or soup.find('.details')
            if desc_elem:
                desc_arabic = desc_elem.get_text(strip=True)
                property_data["description_arabic"] = desc_arabic
                property_data["description_english"] = self.translate_text(desc_arabic)
                
            # Extract amenities
            amenities_elems = soup.find_all('.amenity') or soup.find_all('[class*="amenity"]') or soup.find_all('.feature')
            amenities_arabic = [elem.get_text(strip=True) for elem in amenities_elems]
            property_data["amenities_arabic"] = amenities_arabic
            property_data["amenities_english"] = [self.translate_text(amenity) for amenity in amenities_arabic]
            
            # Extract contact information
            phone_elem = soup.find('.phone') or soup.find('[class*="phone"]') or soup.find('a[href^="tel:"]')
            if phone_elem:
                property_data["contact_phone"] = phone_elem.get_text(strip=True)
                
            # Extract images
            img_elems = soup.find_all('img')
            images = []
            for img in img_elems:
                src = img.get('src') or img.get('data-src')
                if src and any(ext in src.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp']):
                    full_img_url = urljoin(url, src)
                    images.append(full_img_url)
            property_data["images"] = images[:10]  # Limit to first 10 images
            
            # Extract additional details from various elements
            details_section = soup.find('.property-details') or soup.find('.details-section')
            if details_section:
                detail_items = details_section.find_all(['li', 'div', 'span'])
                for item in detail_items:
                    text = item.get_text(strip=True)
                    if text and len(text) > 3:
                        # Try to categorize the detail
                        if any(keyword in text for keyword in ['غرف', 'غرفة', 'room']):
                            property_data["rooms"] = text
                        elif any(keyword in text for keyword in ['طابق', 'دور', 'floor']):
                            property_data["floors"] = text
                        elif any(keyword in text for keyword in ['مفروش', 'furnished']):
                            property_data["furnishing_status"] = text
                            
            return property_data
            
        except Exception as e:
            self.logger.error(f"Error scraping property {url}: {e}")
            return None
            
    def scrape_all_properties(self) -> List[Dict]:
        """Main method to scrape all commercial properties"""
        self.logger.info("Starting Aqar.fm commercial property scraping")
        
        driver = self.setup_selenium_driver()
        
        try:
            # Get all listing URLs
            listing_urls = self.get_commercial_listings_urls(driver)
            
            if not listing_urls:
                self.logger.warning("No listing URLs found")
                return []
                
            # Scrape each property
            self.logger.info(f"Scraping {len(listing_urls)} properties...")
            
            for i, url in enumerate(tqdm(listing_urls, desc="Scraping properties")):
                try:
                    property_data = self.scrape_property_details(url, driver)
                    if property_data:
                        self.properties.append(property_data)
                        
                    # Rate limiting
                    time.sleep(self.delay)  # respect configured delay
                    
                    # Progress logging
                    if (i + 1) % 10 == 0:
                        self.logger.info(f"Scraped {i + 1}/{len(listing_urls)} properties")
                        
                except Exception as e:
                    self.logger.error(f"Error processing URL {url}: {e}")
                    continue
                    
        finally:
            driver.quit()
            
        self.logger.info(f"Scraping completed. Total properties: {len(self.properties)}")
        return self.properties
        
    def save_to_json(self, filename: str = None) -> str:
        """Save scraped data to JSON file"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"aqar_commercial_riyadh_{timestamp}.json"
            
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(self.properties, f, ensure_ascii=False, indent=2)
            
        self.logger.info(f"Data saved to {filename}")
        return filename
        
    def save_to_csv(self, filename: str = None) -> str:
        """Save scraped data to CSV file"""
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"aqar_commercial_riyadh_{timestamp}.csv"
            
        if not self.properties:
            self.logger.warning("No properties to save")
            return filename
            
        # Flatten the data for CSV
        flattened_data = []
        for prop in self.properties:
            flat_prop = {
                "url": prop.get("url", ""),
                "scraped_at": prop.get("scraped_at", ""),
                "title_arabic": prop.get("title_arabic", ""),
                "title_english": prop.get("title_english", ""),
                "type_arabic": prop.get("type_arabic", ""),
                "type_english": prop.get("type_english", ""),
                "location_arabic": prop.get("location_arabic", ""),
                "location_english": prop.get("location_english", ""),
                "price_original": prop.get("price", {}).get("original", ""),
                "price_amount": prop.get("price", {}).get("amount", ""),
                "price_currency": prop.get("price", {}).get("currency", ""),
                "price_period": prop.get("price", {}).get("period", ""),
                "area_original": prop.get("area", {}).get("original", ""),
                "area_value": prop.get("area", {}).get("value", ""),
                "area_unit": prop.get("area", {}).get("unit", ""),
                "rooms": prop.get("rooms", ""),
                "floors": prop.get("floors", ""),
                "description_arabic": prop.get("description_arabic", ""),
                "description_english": prop.get("description_english", ""),
                "amenities_arabic": "; ".join(prop.get("amenities_arabic", [])),
                "amenities_english": "; ".join(prop.get("amenities_english", [])),
                "contact_phone": prop.get("contact_phone", ""),
                "contact_name": prop.get("contact_name", ""),
                "agent_name": prop.get("agent_name", ""),
                "listing_date": prop.get("listing_date", ""),
                "furnishing_status": prop.get("furnishing_status", ""),
                "images_count": len(prop.get("images", [])),
                "images_urls": "; ".join(prop.get("images", [])[:5])  # First 5 images
            }
            flattened_data.append(flat_prop)
        
        # Write CSV using built-in csv module
        fieldnames = list(flattened_data[0].keys())
        with open(filename, 'w', newline='', encoding='utf-8-sig') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            for row in flattened_data:
                writer.writerow(row)
        
        self.logger.info(f"Data saved to {filename}")
        return filename
        
    def generate_summary(self) -> Dict:
        """Generate summary statistics of scraped data"""
        if not self.properties:
            return {"error": "No properties scraped"}
            
        summary = {
            "total_properties": len(self.properties),
            "scrape_date": datetime.now().isoformat(),
            "price_statistics": {},
            "area_statistics": {},
            "property_types": {},
            "locations": {},
            "average_images_per_property": 0
        }
        
        # Price analysis
        prices = []
        for prop in self.properties:
            price_amount = prop.get("price", {}).get("amount", "")
            if price_amount and price_amount.isdigit():
                prices.append(int(price_amount))
                
        if prices:
            summary["price_statistics"] = {
                "min_price": min(prices),
                "max_price": max(prices),
                "average_price": sum(prices) / len(prices),
                "median_price": sorted(prices)[len(prices) // 2]
            }
            
        # Area analysis
        areas = []
        for prop in self.properties:
            area_value = prop.get("area", {}).get("value", "")
            if area_value and area_value.replace(".", "").isdigit():
                areas.append(float(area_value))
                
        if areas:
            summary["area_statistics"] = {
                "min_area": min(areas),
                "max_area": max(areas),
                "average_area": sum(areas) / len(areas)
            }
            
        # Property types
        types = {}
        for prop in self.properties:
            prop_type = prop.get("type_english", "Unknown")
            types[prop_type] = types.get(prop_type, 0) + 1
        summary["property_types"] = types
        
        # Images
        total_images = sum(len(prop.get("images", [])) for prop in self.properties)
        summary["average_images_per_property"] = total_images / len(self.properties) if self.properties else 0
        
        return summary


def main():
    """Main execution function"""
    scraper = AqarScraper()
    
    try:
        # Scrape all properties
        properties = scraper.scrape_all_properties()
        
        if properties:
            # Save data
            json_file = scraper.save_to_json()
            csv_file = scraper.save_to_csv()
            
            # Generate and save summary
            summary = scraper.generate_summary()
            
            summary_file = f"scraping_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            with open(summary_file, 'w', encoding='utf-8') as f:
                json.dump(summary, f, ensure_ascii=False, indent=2)
                
            print(f"\n{'='*50}")
            print("SCRAPING COMPLETED SUCCESSFULLY")
            print(f"{'='*50}")
            print(f"Total properties scraped: {len(properties)}")
            print(f"JSON file: {json_file}")
            print(f"CSV file: {csv_file}")
            print(f"Summary file: {summary_file}")
            print(f"{'='*50}")
            
            # Print summary
            print("\nSUMMARY:")
            for key, value in summary.items():
                if isinstance(value, dict):
                    print(f"{key}:")
                    for k, v in value.items():
                        print(f"  {k}: {v}")
                else:
                    print(f"{key}: {value}")
                    
        else:
            print("No properties were scraped. Please check the logs for errors.")
            
    except Exception as e:
        logging.error(f"Main execution error: {e}")
        raise


if __name__ == "__main__":
    main()