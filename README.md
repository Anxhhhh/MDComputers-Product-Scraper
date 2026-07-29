# mdcomputers-product-scraper

A production-quality Python web scraper for extracting product information from the MDComputers search page.

## Features
- Searches for products based on a command-line search term.
- Extracts Product Name, Price, Availability, Product URL, Image URL, and Brand.
- Exports data to a nicely formatted terminal table and a `products.csv` file.
- Handles pagination to scrape all available results.
- Includes retries, timeouts, and custom headers for robust scraping.

## Dependencies
- Python 3.12+
- `requests`
- `beautifulsoup4`
- `pandas`
- `lxml`

## Installation

1. Navigate to the project directory:
   ```bash
   cd mdcomputers-product-scraper
   ```

2. Create a virtual environment:
   ```bash
   python -m venv venv
   ```

3. Activate the virtual environment:
   - On Windows:
     ```bash
     venv\Scripts\activate
     ```
   - On macOS/Linux:
     ```bash
     source venv/bin/activate
     ```

4. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

Run the script by passing your search term as an argument:

```bash
python scraper.py "external harddrive"
```

## Output Example

**Terminal Output:**
```
Found 15 products across 2 pages.

                                     Product Name     Price Availability                                        Product URL                                          Image URL             Brand
0  Seagate Expansion 1TB External HDD ...         ₹4,500.00     In Stock  https://mdcomputers.in/seagate-expansion...  https://mdcomputers.in/image/cache/catalog...           Seagate
1  WD My Passport 2TB External HDD ...            ₹6,200.00 Out Of Stock  https://mdcomputers.in/wd-my-passport-2t...  https://mdcomputers.in/image/cache/catalog...  Western Digital
...

Data successfully saved to products.csv
```

**CSV Output:**
The generated `products.csv` will contain the following columns:
`Product Name`, `Price`, `Availability`, `Product URL`, `Image URL`, `Brand`.
# MDComputers-Product-Scraper
