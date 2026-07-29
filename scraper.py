import argparse
import sys
import logging
import urllib.parse
import requests
import time
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from bs4 import BeautifulSoup
import pandas as pd
import cloudscraper
import os
from tabulate import tabulate

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)

class MDComputersScraper:
    def __init__(self, search_term: str):
        self.search_term = search_term
        self.base_url = "https://mdcomputers.in"
        self.search_url = f"{self.base_url}/?route=product/search&search={urllib.parse.quote(search_term)}"
        self.session = self._create_session()

    def _create_session(self) -> cloudscraper.CloudScraper:
        """Create a cloudscraper session to bypass Cloudflare, with retries."""
        # Using cloudscraper which acts like a requests.Session but handles Cloudflare JS challenges
        session = cloudscraper.create_scraper(
            browser={
                'browser': 'chrome',
                'platform': 'windows',
                'desktop': True
            }
        )
        
        # Retry logic for resilience
        retries = Retry(
            total=5,
            backoff_factor=1,
            status_forcelist=[500, 502, 503, 504],
            allowed_methods=["GET"]
        )
        adapter = HTTPAdapter(max_retries=retries)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        return session

    def fetch_page(self, url: str, timeout: int = 15) -> str | None:
        """Fetch the HTML content of the page and add debugging information."""
        try:
            logging.debug(f"Fetching URL: {url}")
            response = self.session.get(url, timeout=timeout)
            
            # Debugging requirement (Task 3)
            logging.info(f"HTTP Status Code: {response.status_code}")
            logging.info(f"Final URL after redirects: {response.url}")
            logging.info(f"Response Preview (first 500 chars): {response.text[:500].replace('\n', ' ')}")
            
            with open("response.html", "w", encoding="utf-8") as f:
                f.write(response.text)
            logging.info("Complete response saved to response.html")
            
            response.raise_for_status()
            return response.text
        except requests.exceptions.Timeout:
            logging.error(f"Timeout occurred while trying to fetch {url}.")
        except requests.exceptions.ConnectionError:
            logging.error(f"Connection error occurred while trying to fetch {url}.")
        except requests.exceptions.HTTPError as e:
            if response.status_code == 403:
                logging.error(f"HTTP 403 Forbidden. The request was blocked (likely by Cloudflare). URL: {url}")
            else:
                logging.error(f"HTTP error {response.status_code} occurred while trying to fetch {url}: {e}")
        except requests.exceptions.RequestException as e:
            logging.error(f"An error occurred while fetching {url}: {e}", exc_info=True)
        return None

    def parse_product(self, product_div) -> dict:
        """Parse a single product div to extract information."""
        product = {
            "Product Name": "Unknown",
            "Brand": "Unknown",
            "Price": "Unknown",
            "Original Price": "-",
            "Availability": "Unknown",
            "Product URL": "Unknown",
            "Image URL": "Unknown"
        }

        try:
            # Extract URL and Name
            name_tag = product_div.select_one('.product-entities-title a, h3 a, .caption h4 a')
            if name_tag:
                product["Product Name"] = name_tag.text.strip()
                product["Product URL"] = name_tag.get('href', '').strip()
                
                # Brand is often the first word in the title (e.g. Asus, MSI, Gigabyte)
                first_word = product["Product Name"].split(' ')[0]
                if first_word.isalpha():
                    product["Brand"] = first_word

            # Extract Price
            price_ins = product_div.select_one('.price .ins .amount')
            price_del = product_div.select_one('.price .del .amount')
            if price_ins:
                product["Price"] = price_ins.text.strip()
                if price_del:
                    product["Original Price"] = price_del.text.strip()
            else:
                price_tag = product_div.select_one('.price .amount, .price')
                if price_tag:
                    product["Price"] = price_tag.text.strip()
            
            # Extract Image URL
            img_tag = product_div.select_one('.product-image-link img, .image img')
            if img_tag:
                product["Image URL"] = img_tag.get('src', img_tag.get('data-src', '')).strip()

            # Extract Availability
            cart_button = product_div.select_one('.add_to_cart_button, .product-add-cart-icon button')
            if cart_button:
                btn_text = cart_button.text.strip().lower()
                if "out of stock" in btn_text:
                    product["Availability"] = "Out Of Stock"
                else:
                    product["Availability"] = "In Stock"
            else:
                stock_label = product_div.select_one('.stock-status, .out-of-stock')
                if stock_label:
                    product["Availability"] = stock_label.text.strip()
                else:
                    # Often if there's no add to cart button it's out of stock
                    product["Availability"] = "Out Of Stock (No Button)"

        except Exception as e:
            logging.error(f"Error parsing product: {e}", exc_info=True)

        return product

    def scrape(self) -> list[dict]:
        """Scrape all products matching the search term, including pagination."""
        all_products = []
        current_url = self.search_url
        page_num = 1

        logging.info(f"Starting scrape for: '{self.search_term}'")

        while current_url:
            logging.info(f"--- Scraping page {page_num} ---")
            html_content = self.fetch_page(current_url)
            
            if not html_content:
                logging.error(f"Failed to retrieve content for page {page_num}. Stopping pagination.")
                break
            
            try:
                soup = BeautifulSoup(html_content, 'lxml')
            except Exception as e:
                logging.error(f"Failed to parse HTML with lxml. Is it installed? {e}")
                break

            # Find product containers using updated selectors
            product_divs = soup.select('.product-grid-item, .product-layout, .product-item')
            
            if not product_divs:
                logging.info(f"No products found on page {page_num}.")
                break
                
            logging.info(f"Found {len(product_divs)} products on page {page_num}.")
                
            for div in product_divs:
                product_data = self.parse_product(div)
                all_products.append(product_data)

            # Look for next page URL in pagination
            next_link = soup.select_one('ul.pagination li a[rel="next"]')
            if not next_link:
                # Sometimes it's just 'a' containing '>'
                next_link = soup.select_one('ul.pagination li a:-soup-contains(">")')
            
            if next_link and next_link.get('href'):
                current_url = next_link['href']
                page_num += 1
            else:
                current_url = None

        logging.info(f"Completed scraping. Total products extracted: {len(all_products)}")
        return all_products

def main():
    parser = argparse.ArgumentParser(description="Scrape product data from MDComputers.")
    parser.add_argument("search_term", type=str, help="The product name to search for.")
    args = parser.parse_args()

    start_time = time.time()
    
    scraper = MDComputersScraper(args.search_term)
    products = scraper.scrape()

    if not products:
        print("\nNo products were found for the search term:", args.search_term)
        return

    # Create DataFrame
    df = pd.DataFrame(products)

    # Export to CSV with full values
    csv_filename = "products.csv"
    try:
        df.to_csv(csv_filename, index=False, encoding='utf-8')
    except Exception as e:
        logging.error(f"Failed to save to CSV: {e}", exc_info=True)

    # Prepare DataFrame for console output by dropping URL columns to prevent wrapping
    console_df = df.copy()
    if 'Product URL' in console_df.columns:
        console_df.drop('Product URL', axis=1, inplace=True)
    if 'Image URL' in console_df.columns:
        console_df.drop('Image URL', axis=1, inplace=True)

    # Print the dataframe using tabulate
    table_str = tabulate(console_df, headers='keys', tablefmt='rounded_outline', showindex=False)
    print("\n" + table_str.encode(sys.stdout.encoding, errors='replace').decode(sys.stdout.encoding) + "\n")
        
    execution_time = time.time() - start_time
    print(f"\n--- Scraping Summary ---")
    print(f"Total products scraped: {len(products)}")
    print(f"Time taken: {execution_time:.2f} seconds")
    print(f"Products successfully saved to: {os.path.abspath(csv_filename)}")

if __name__ == "__main__":
    main()
