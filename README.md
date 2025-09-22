# Aqar.fm Commercial Property Scraper

A comprehensive web scraping solution for extracting commercial rental property data from Aqar.fm, specifically targeting commercial properties in Riyadh, Saudi Arabia.

## Features

- **Comprehensive Data Extraction**: Scrapes all available commercial property details including:
  - Property title and type (office, shop, warehouse, etc.)
  - Location details (full address, neighborhood)
  - Rental prices in SAR with period information
  - Property size/area in square meters
  - Number of rooms/floors
  - Full property descriptions
  - Amenities and features
  - Contact information
  - Property images
  - Listing dates

- **Arabic to English Translation**: Automatically translates all Arabic content to English while preserving original text for verification

- **Multiple Output Formats**: Exports data in JSON, CSV, and Excel formats

- **Intelligent Pagination**: Handles multiple pages of listings automatically

- **Rate Limiting**: Respects server resources with configurable delays

- **Duplicate Detection**: Prevents scraping the same property multiple times

- **Comprehensive Logging**: Detailed logs for monitoring and debugging

- **Data Validation**: Validates and cleans extracted data

## Installation

1. **Clone or download the project files**

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Install Chrome WebDriver** (handled automatically by webdriver-manager)

## Usage

### Basic Usage

Run the scraper with default settings:
```bash
python run_scraper.py
```

### Advanced Usage

```bash
# Scrape with custom settings
python run_scraper.py --max-pages 100 --delay 2.0 --verbose

# Save only JSON format
python run_scraper.py --format json

# Save to specific directory
python run_scraper.py --output-dir ./scraped_data

# Full command with all options
python run_scraper.py --max-pages 50 --delay 1.5 --format both --output-dir ./results --verbose
```

### Command Line Options

- `--max-pages`: Maximum number of pages to scrape (default: 50)
- `--delay`: Delay between requests in seconds (default: 1.0)
- `--format`: Output format - 'json', 'csv', or 'both' (default: both)
- `--output-dir`: Directory to save output files (default: current directory)
- `--verbose`: Enable detailed logging

### Direct Script Usage

You can also run the main scraper directly:
```bash
python aqar_scraper.py
```

## Output Files

The scraper generates several output files:

1. **JSON File**: `aqar_commercial_riyadh_YYYYMMDD_HHMMSS.json`
   - Complete structured data with all fields
   - Preserves data types and nested structures

2. **CSV File**: `aqar_commercial_riyadh_YYYYMMDD_HHMMSS.csv`
   - Flattened data suitable for spreadsheet analysis
   - All text fields included

3. **Summary File**: `summary_YYYYMMDD_HHMMSS.json`
   - Statistics and analysis of scraped data
   - Price ranges, property types, etc.

4. **Log File**: `scraper_YYYYMMDD.log`
   - Detailed execution logs

## Data Structure

Each property record contains:

```json
{
  "url": "Property URL",
  "scraped_at": "ISO timestamp",
  "title_arabic": "Original Arabic title",
  "title_english": "Translated English title",
  "type_arabic": "Property type in Arabic",
  "type_english": "Property type in English",
  "location_arabic": "Location in Arabic",
  "location_english": "Location in English",
  "price": {
    "original": "Original price text",
    "amount": "Numeric amount",
    "currency": "SAR",
    "period": "monthly/yearly/etc"
  },
  "area": {
    "original": "Original area text",
    "value": "Numeric value",
    "unit": "sqm/sqft"
  },
  "description_arabic": "Full description in Arabic",
  "description_english": "Translated description",
  "amenities_arabic": ["List of amenities in Arabic"],
  "amenities_english": ["Translated amenities"],
  "contact_phone": "Phone number",
  "images": ["Array of image URLs"],
  "additional_details": {}
}
```

## Configuration

The scraper can be customized by modifying `config.py`:

- **Search parameters**: Target city, property type, filters
- **Scraping settings**: Delays, timeouts, retry limits
- **Translation settings**: Languages, batch sizes
- **Output settings**: File formats, image inclusion
- **CSS selectors**: Update if website structure changes

## Ethical Considerations

This scraper is designed to be respectful and ethical:

- **Rate Limiting**: Configurable delays between requests
- **Robots.txt Compliance**: Respects website policies
- **No Overloading**: Reasonable request frequency
- **Error Handling**: Graceful failure handling
- **Logging**: Transparent operation tracking

## Troubleshooting

### Common Issues

1. **No properties found**:
   - Check if the website structure has changed
   - Verify CSS selectors in `config.py`
   - Check internet connection

2. **Translation errors**:
   - Ensure stable internet connection
   - Google Translate API may have rate limits

3. **Chrome driver issues**:
   - Update Chrome browser
   - Clear browser cache
   - Check firewall settings

4. **Memory issues with large datasets**:
   - Reduce `max_pages` parameter
   - Increase system RAM
   - Process in smaller batches

### Debugging

Enable verbose logging for detailed information:
```bash
python run_scraper.py --verbose
```

Check the log files for specific error messages and stack traces.

## Legal Notice

This tool is for educational and research purposes. Users are responsible for:

- Complying with Aqar.fm's Terms of Service
- Respecting robots.txt and rate limits
- Using scraped data ethically and legally
- Not overloading the target website

## Dependencies

- **requests**: HTTP requests
- **beautifulsoup4**: HTML parsing
- **selenium**: Browser automation
- **pandas**: Data manipulation
- **googletrans**: Text translation
- **webdriver-manager**: Chrome driver management
- **fake-useragent**: User agent rotation
- **tqdm**: Progress bars

## Support

For issues or questions:

1. Check the log files for error details
2. Verify all dependencies are installed
3. Ensure Chrome browser is up to date
4. Check internet connectivity

## Version History

- **v1.0**: Initial release with comprehensive scraping capabilities
- Supports commercial properties in Riyadh
- Arabic to English translation
- Multiple output formats
- Rate limiting and error handling