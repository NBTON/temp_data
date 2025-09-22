#!/usr/bin/env python3
"""
Simple runner script for the Aqar.fm scraper
"""

import sys
import os
import argparse
from datetime import datetime
import logging

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from aqar_scraper import AqarScraper


def setup_logging(verbose: bool = False):
    """Setup logging configuration"""
    level = logging.DEBUG if verbose else logging.INFO
    
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(f'scraper_{datetime.now().strftime("%Y%m%d")}.log'),
            logging.StreamHandler(sys.stdout)
        ]
    )


def main():
    """Main execution function with command line arguments"""
    parser = argparse.ArgumentParser(
        description='Scrape commercial properties from Aqar.fm in Riyadh'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    parser.add_argument(
        '--max-pages',
        type=int,
        default=50,
        help='Maximum number of pages to scrape (default: 50)'
    )
    
    parser.add_argument(
        '--output-dir',
        type=str,
        default='.',
        help='Output directory for scraped data (default: current directory)'
    )
    
    parser.add_argument(
        '--format',
        choices=['json', 'csv', 'both'],
        default='both',
        help='Output format (default: both)'
    )
    
    parser.add_argument(
        '--delay',
        type=float,
        default=1.0,
        help='Delay between requests in seconds (default: 1.0)'
    )
    
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(args.verbose)
    logger = logging.getLogger(__name__)
    
    try:
        logger.info("Starting Aqar.fm scraper...")
        logger.info(f"Configuration: max_pages={args.max_pages}, delay={args.delay}")
        
        # Create scraper instance
        scraper = AqarScraper()
        
        # Update configuration based on arguments
        scraper.max_pages = args.max_pages
        scraper.delay = args.delay
        
        # Change to output directory
        if args.output_dir != '.':
            os.makedirs(args.output_dir, exist_ok=True)
            os.chdir(args.output_dir)
        
        # Run scraping
        properties = scraper.scrape_all_properties()
        
        if not properties:
            logger.error("No properties were scraped!")
            return 1
        
        # Save data based on format preference
        files_created = []
        
        if args.format in ['json', 'both']:
            json_file = scraper.save_to_json()
            files_created.append(json_file)
            logger.info(f"JSON data saved to: {json_file}")
        
        if args.format in ['csv', 'both']:
            csv_file = scraper.save_to_csv()
            files_created.append(csv_file)
            logger.info(f"CSV data saved to: {csv_file}")
        
        # Generate summary
        summary = scraper.generate_summary()
        summary_file = f"summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        import json
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)
        
        files_created.append(summary_file)
        
        # Print results
        print(f"\n{'='*60}")
        print("SCRAPING COMPLETED SUCCESSFULLY!")
        print(f"{'='*60}")
        print(f"Properties scraped: {len(properties)}")
        print(f"Files created: {', '.join(files_created)}")
        print(f"{'='*60}")
        
        # Print summary statistics
        print("\nSUMMARY STATISTICS:")
        print(f"Total properties: {summary.get('total_properties', 0)}")
        
        price_stats = summary.get('price_statistics', {})
        if price_stats:
            print(f"Price range: {price_stats.get('min_price', 0):,} - {price_stats.get('max_price', 0):,} SAR")
            print(f"Average price: {price_stats.get('average_price', 0):,.0f} SAR")
        
        area_stats = summary.get('area_statistics', {})
        if area_stats:
            print(f"Area range: {area_stats.get('min_area', 0):.1f} - {area_stats.get('max_area', 0):.1f} sqm")
            print(f"Average area: {area_stats.get('average_area', 0):.1f} sqm")
        
        property_types = summary.get('property_types', {})
        if property_types:
            print("\nProperty types found:")
            for prop_type, count in property_types.items():
                print(f"  {prop_type}: {count}")
        
        logger.info("Scraping process completed successfully!")
        return 0
        
    except KeyboardInterrupt:
        logger.info("Scraping interrupted by user")
        return 1
    except Exception as e:
        logger.error(f"Scraping failed with error: {e}")
        return 1


if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)