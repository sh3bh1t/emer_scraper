import time
import csv
import re
import os
import threading
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException, StaleElementReferenceException
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys

# Global variables - CONFIGURE THESE AS NEEDED
BASE_URL = "https://www.amazon.in/s?i=grocery&rh=n%3A4859493031&s=popularity-rank&fs=true&page=1&xpid=VPipbyzd21TDh&qid=1758869245&ref=sr_pg_2"
TOTAL_PAGES = 325
OUTPUT_FILENAME = "ready_to_eat_and_cook.csv" 

# Pincodes to scrape - will create folders with these names
PINCODE_1 = "400066"
PINCODE_2 = "226021"
PINCODES = [PINCODE_1, PINCODE_2]

# Browser configuration
HEADLESS_MODE = True  # Change to True for headless mode
USE_DIFFERENT_BROWSERS = True  # Change to False to use only standard Chrome

def setup_driver(pincode):
    """Set up browser driver with stealth options"""
    if USE_DIFFERENT_BROWSERS:
        # Use different Chromium-based browsers for different pincodes
        if pincode == PINCODE_1:
            return setup_chrome_driver("Chrome", pincode)
        else:
            return setup_chrome_driver("Chrome-Edge", pincode)  # Chrome with Edge user agent
    else:
        return setup_chrome_driver("Chrome", pincode)

def setup_chrome_driver(browser_type, pincode):
    """Set up Chrome driver with different configurations for each pincode"""
    chrome_options = Options()
    
    # Headless mode configuration
    if HEADLESS_MODE:
        chrome_options.add_argument("--headless=new")  # New headless mode
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        print(f"🚀 {browser_type} running in HEADLESS mode for pincode {pincode}")
    else:
        print(f"🚀 {browser_type} running in VISIBLE mode for pincode {pincode}")
    
    # Different configurations based on browser type
    if browser_type == "Chrome":
        # Standard Chrome configuration
        user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        window_size = "1920,1080"
    else:  # Chrome-Edge (Chrome with Edge user agent)
        # Chrome masquerading as Edge
        user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0"
        window_size = "1366,768"  # Different window size
    
    # Common stealth options
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    chrome_options.add_argument("--disable-extensions")
    chrome_options.add_argument("--disable-notifications")
    chrome_options.add_argument("--disable-popup-blocking")
    chrome_options.add_argument(f"--user-agent={user_agent}")
    chrome_options.add_argument(f"--window-size={window_size}")
    chrome_options.add_argument("--disable-web-security")
    chrome_options.add_argument("--allow-running-insecure-content")
    chrome_options.add_argument("--disable-features=VizDisplayCompositor")
    chrome_options.add_argument("--disable-background-timer-throttling")
    chrome_options.add_argument("--disable-backgrounding-occluded-windows")
    chrome_options.add_argument("--disable-renderer-backgrounding")
    
    # Additional variations for each pincode
    if pincode == PINCODE_1:
        # Pincode 1 specific settings
        chrome_options.add_argument("--lang=en-US")
        chrome_options.add_argument("--timezone=Asia/Kolkata")
    else:
        # Pincode 2 specific settings  
        chrome_options.add_argument("--lang=en-IN")
        chrome_options.add_argument("--timezone=Asia/Kolkata")
        chrome_options.add_argument("--force-device-scale-factor=1.0")
    
    # Additional anti-detection measures
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation", "enable-logging"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    
    try:
        driver = webdriver.Chrome(options=chrome_options)
        
        # Execute stealth scripts with variations
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        driver.execute_cdp_cmd('Network.setUserAgentOverride', {
            "userAgent": user_agent
        })
        
        # Additional anti-detection with variations based on pincode
        stealth_script = '''
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
            Object.defineProperty(navigator, 'plugins', {
                get: () => [1, 2, 3, 4, 5]
            });
        '''
        
        if pincode == PINCODE_2:
            stealth_script += '''
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['en-IN', 'en']
                });
            '''
        else:
            stealth_script += '''
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['en-US', 'en']
                });
            '''
        
        driver.execute_cdp_cmd('Page.addScriptToEvaluateOnNewDocument', {
            'source': stealth_script
        })
        
        return driver
    except Exception as e:
        print(f"❌ {browser_type} setup failed: {e}")
        print("🔄 Falling back to basic Chrome...")
        # Fallback to basic Chrome
        return webdriver.Chrome()

def set_delivery_pincode(driver, pincode):
    """Set the delivery pincode before scraping"""
    print(f"🚚 Setting delivery pincode to: {pincode}")
    
    try:
        # Click on the delivery location button
        location_button = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.ID, "nav-global-location-popover-link"))
        )
        location_button.click()
        print("✓ Clicked on location button")
        time.sleep(2)
        
        # Wait for the popup to appear and enter pincode
        pincode_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, "GLUXZipUpdateInput"))
        )
        pincode_input.clear()
        pincode_input.send_keys(pincode)
        print("✓ Entered pincode")
        time.sleep(1)
        
        # Press Enter to submit
        pincode_input.send_keys(Keys.RETURN)
        print("✓ Submitted pincode")
        
        # Wait for the page to reload with new location
        time.sleep(5)
        
        # Sometimes Amazon shows a confirmation dialog, handle it
        try:
            apply_button = driver.find_element(By.CSS_SELECTOR, "input[aria-labelledby='GLUXZipUpdate-announce']")
            apply_button.click()
            print("✓ Clicked apply button")
            time.sleep(3)
        except:
            pass  # No confirmation dialog, continue
        
        print("✅ Pincode set successfully")
        return True
        
    except Exception as e:
        print(f"❌ Failed to set pincode: {str(e)}")
        return False

def extract_price_brute_force(driver, container):
    """BRUTE FORCE price extraction - this WILL work"""
    
    methods = [
        lambda: extract_from_html(container),
        lambda: extract_with_js(driver, container),
        lambda: extract_from_text(container),
        lambda: find_all_prices(container),
        lambda: parse_outer_html(container),
        lambda: xpath_search(container),
        lambda: css_selector_cascade(container),
    ]
    
    for i, method in enumerate(methods, 1):
        try:
            price = method()
            if price and price != "Not available" and "₹" in str(price):
                print(f"      ✓ Method {i} SUCCESS: {price}")
                return price
            elif price:
                print(f"      ✗ Method {i} found: {price} (invalid)")
        except Exception as e:
            print(f"      ✗ Method {i} failed: {str(e)}")
            continue
    
    return "Not available"

def extract_from_html(container):
    """Extract price directly from HTML content"""
    html = container.get_attribute('innerHTML')
    
    offscreen_pattern = r'<span class="a-offscreen">(₹[^<]+)</span>'
    matches = re.findall(offscreen_pattern, html)
    if matches:
        return matches[0]
    
    price_patterns = [
        r'₹\s*\d+\.?\d*',
        r'Rs\.\s*\d+\.?\d*',
        r'INR\s*\d+\.?\d*'
    ]
    
    for pattern in price_patterns:
        matches = re.findall(pattern, html, re.IGNORECASE)
        if matches:
            for match in matches:
                if not any(x in html.lower() for x in ['/100g', '/kg', '/g', '/ml', '/l']):
                    return match
    
    return "Not available"

def extract_with_js(driver, container):
    """Use JavaScript to extract prices"""
    script = """
    var container = arguments[0];
    
    var offscreenElements = container.querySelectorAll('.a-offscreen');
    for (var i = 0; i < offscreenElements.length; i++) {
        var text = offscreenElements[i].textContent || offscreenElements[i].innerText;
        if (text && text.includes('₹')) {
            return text.trim();
        }
    }
    
    var priceElements = container.querySelectorAll('.a-price');
    for (var i = 0; i < priceElements.length; i++) {
        var offscreen = priceElements[i].querySelector('.a-offscreen');
        if (offscreen) {
            var text = offscreen.textContent || offscreen.innerText;
            if (text && text.includes('₹')) {
                return text.trim();
            }
        }
    }
    
    var text = container.textContent || container.innerText;
    var priceRegex = /₹\\s*[\\d,]+(?:\\.[\\d]{2})?/g;
    var matches = text.match(priceRegex);
    if (matches) {
        for (var i = 0; i < matches.length; i++) {
            if (!text.toLowerCase().includes('/100g') && 
                !text.toLowerCase().includes('/kg') && 
                !text.toLowerCase().includes('/g')) {
                return matches[i];
            }
        }
        return matches[0];
    }
    
    return "Not available";
    """
    
    result = driver.execute_script(script, container)
    return result if result != "Not available" else "Not available"

def extract_from_text(container):
    """Extract price from visible text"""
    text = container.text
    
    price_pattern = r'₹\s*[\d,]+\.?\d*'
    matches = re.findall(price_pattern, text)
    
    if matches:
        for i, match in enumerate(matches):
            if i == 0 or not any(x in text.lower() for x in ['/100g', '/kg', '/g', '/ml', '/l']):
                return match
        return matches[0]
    
    return "Not available"

def find_all_prices(container):
    """Find all price elements using multiple selectors"""
    price_selectors = [
        "span.a-price .a-offscreen",
        ".a-offscreen",
        "span.a-price",
        "[data-a-size='xl'] .a-offscreen",
        "[data-a-color='base'] .a-offscreen"
    ]
    
    for selector in price_selectors:
        try:
            elements = container.find_elements(By.CSS_SELECTOR, selector)
            for elem in elements:
                try:
                    price_text = elem.text.strip()
                    if price_text and "₹" in price_text:
                        parent_text = elem.find_element(By.XPATH, "./..").text
                        if not any(x in parent_text.lower() for x in ['/100g', '/kg', '/g']):
                            return price_text
                except:
                    continue
        except:
            continue
    
    return "Not available"

def parse_outer_html(container):
    """Parse the outer HTML of the container"""
    outer_html = container.get_attribute('outerHTML')
    
    patterns = [
        r'<span class="a-offscreen">(₹[^<]+)</span>',
        r'aria-hidden="true">₹([^<]+)</span>',
        r'data-a-size="xl"[^>]*>.*?<span class="a-offscreen">(₹[^<]+)</span>',
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, outer_html, re.DOTALL)
        if matches:
            for match in matches:
                if "₹" in match:
                    return match.strip()
    
    return "Not available"

def xpath_search(container):
    """Use XPath to find prices"""
    xpaths = [
        ".//span[@class='a-offscreen']",
        ".//span[contains(@class, 'a-price')]//span[@class='a-offscreen']",
        ".//span[contains(text(), '₹')]"
    ]
    
    for xpath in xpaths:
        try:
            elements = container.find_elements(By.XPATH, xpath)
            for elem in elements:
                price_text = elem.text.strip()
                if price_text and "₹" in price_text:
                    return price_text
        except:
            continue
    
    return "Not available"

def css_selector_cascade(container):
    """Try multiple CSS selector combinations"""
    selectors_combinations = [
        "span.a-price[data-a-size='xl'] span.a-offscreen",
        "span.a-price[data-a-color='base'] span.a-offscreen",
        "span.a-price span.a-offscreen",
        "span.a-offscreen"
    ]
    
    for selector in selectors_combinations:
        try:
            elements = container.find_elements(By.CSS_SELECTOR, selector)
            for elem in elements:
                price_text = elem.text.strip()
                if price_text and "₹" in price_text:
                    return price_text
        except:
            continue
    
    return "Not available"

def extract_quantity_from_title(title):
    """Extract quantity from product title with comprehensive pattern matching"""
    if not title or title == "Not available":
        return "Not available"
    
    patterns = [
        r'(\d+\.?\d*\s*(?:g|G|gram|grams|gm|gms|Gms|Grams|GRAM|GRAMS)\b)',
        r'(\d+\.?\d*\s*Grams?\b)',
        r'(\d+\.?\d*\s*GM\b)',
        r'(\d+\.?\d*\s*(?:kg|Kg|KG|kilo|kilos|kilogram|kilograms|Kilo|Kilos|Kilogram|KILOGRAM)\b)',
        r'(\d+\.?\d*\s*KGs?\b)',
        r'(\d+\.?\d*\s*(?:ml|Ml|ML|milliliter|milliliters|Milliliter|MILLILITER)\b)',
        r'(\d+\.?\d*\s*mL\b)',
        r'(\d+\.?\d*\s*(?:l|L|liter|liters|litre|litres|Liter|Litre|LITER|LITRE)\b)',
        r'(\d+\s*pack\b)',
        r'(\d+\s*Pack\b)',
        r'(\d+\s*PACK\b)',
        r'(pack\s+of\s+\d+)',
        r'(Pack\s+of\s+\d+)',
        r'(\d+\s*pieces?\b)',
        r'(\d+\s*Pieces?\b)',
        r'(\d+\s*pcs?\b)',
        r'(\d+\s*Pcs?\b)',
        r'(\d+\s*units?\b)',
        r'(\d+\s*Units?\b)',
        r'(\d+\s*items?\b)',
        r'(\d+\s*Items?\b)',
        r'(\d+\.?\d*\s*(?:g|kg|ml|l|pack|pcs|pieces?|units?|items?)\b)',
        r'(\d+\.?\d*\s*(?:g|kg|ml|l)\b)',
        r'(\d+x\d+\s*(?:g|kg|ml|l)\b)',
        r'(\d+\s*x\s*\d+\s*(?:g|kg|ml|l)\b)',
        r'(\d+\s*-\s*\d+\s*(?:g|kg|ml|l)\b)',
    ]
    
    for pattern in patterns:
        matches = re.findall(pattern, title, re.IGNORECASE)
        if matches:
            quantity = matches[0].strip()
            print(f"      Quantity found: {quantity}")
            return quantity
    
    print(f"      No quantity pattern matched")
    return "Not available"

def get_product_identifier(container):
    """Get a unique identifier for the product to avoid duplicates"""
    try:
        asin = container.get_attribute('data-asin')
        if asin:
            return f"asin_{asin}"
        
        try:
            title_element = container.find_element(By.CSS_SELECTOR, "h2 a span")
            product_name = title_element.text.strip()
            quantity = extract_quantity_from_title(product_name)
            return f"name_{product_name}_{quantity}"
        except:
            pass
        
        return f"container_{id(container)}"
        
    except Exception as e:
        return f"error_{id(container)}"

def scrape_products_from_page(driver, page_number, unique_products_set):
    """Scrape all products from a single page with duplicate prevention"""
    products = []
    products_added_this_page = 0
    duplicates_skipped_this_page = 0
    
    try:
        time.sleep(5)
        product_containers = driver.find_elements(By.CSS_SELECTOR, "div[data-component-type='s-search-result']")
        print(f"Found {len(product_containers)} product containers")
        
        for i, container in enumerate(product_containers, 1):
            print(f"\n--- Processing Product {i} ---")
            
            try:
                product_id = get_product_identifier(container)
                print(f"  Product ID: {product_id}")
                
                if product_id in unique_products_set:
                    print(f"  ⚠️  DUPLICATE - Skipping product")
                    duplicates_skipped_this_page += 1
                    continue
                
                product_name = "Not available"
                try:
                    title_element = container.find_element(By.CSS_SELECTOR, "h2 a span")
                    product_name = title_element.text.strip()
                except:
                    try:
                        title_element = container.find_element(By.CSS_SELECTOR, "h2 span")
                        product_name = title_element.text.strip()
                    except:
                        pass
                
                print(f"  Product: {product_name[:80]}...")
                quantity = extract_quantity_from_title(product_name)
                print(f"  Quantity: {quantity}")
                
                print("  Extracting price...")
                price = extract_price_brute_force(driver, container)
                
                product_data = {
                    'name': product_name,
                    'quantity': quantity,
                    'price': price,
                    'identifier': product_id
                }
                
                products.append(product_data)
                unique_products_set.add(product_id)
                products_added_this_page += 1
                
                print(f"  ✅ UNIQUE PRODUCT ADDED - Price: {price}")
                
            except Exception as e:
                print(f"  ✗ Error with product {i}: {str(e)}")
                continue
                
    except Exception as e:
        print(f"Error on page {page_number}: {str(e)}")
    
    print(f"\n  📊 Page {page_number} Summary:")
    print(f"     Added: {products_added_this_page} unique products")
    print(f"     Duplicates skipped: {duplicates_skipped_this_page}")
    
    return products

def scrape_all_pages(driver, base_url, total_pages):
    """Scrape all pages with unique product tracking"""
    all_products = []
    unique_products_set = set()
    total_duplicates_skipped = 0
    
    for page in range(1, total_pages + 1):
        print(f"\n{'='*80}")
        print(f"🔄 PROCESSING PAGE {page}/{total_pages}")
        print(f"{'='*80}")
        
        try:
            page_url = base_url.replace("page=1", f"page={page}")
            print(f"Loading: {page_url}")
            driver.get(page_url)
            time.sleep(7)
            
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            driver.execute_script("window.scrollTo(0, 0);")
            time.sleep(2)
            
            page_products = scrape_products_from_page(driver, page, unique_products_set)
            all_products.extend(page_products)
            
            total_duplicates_skipped += (len(driver.find_elements(By.CSS_SELECTOR, "div[data-component-type='s-search-result']")) - len(page_products))
            
            print(f"✓ Page {page} completed: {len(page_products)} unique products added")
            print(f"📈 Running total: {len(all_products)} unique products so far")
            time.sleep(4)
            
        except Exception as e:
            print(f"✗ Error with page {page}: {str(e)}")
            continue
    
    print(f"\n🎯 GLOBAL SUMMARY:")
    print(f"   Total unique products collected: {len(all_products)}")
    print(f"   Total duplicates skipped: {total_duplicates_skipped}")
    
    return all_products

def save_to_csv(products, filename):
    """Save to CSV - all unique products including those without prices"""
    if not products:
        print("No products to save!")
        return
    
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['name of product', 'quantity', 'price']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        
        for product in products:
            writer.writerow({
                'name of product': product['name'],
                'quantity': product['quantity'],
                'price': product['price']
            })
    
    print(f"✓ Saved {len(products)} UNIQUE products to {filename}")

def scrape_for_pincode(pincode):
    """Scrape products for a specific pincode"""
    print(f"\n🎯 STARTING SCRAPER FOR PINCODE: {pincode}")
    
    folder_name = str(pincode)
    if not os.path.exists(folder_name):
        os.makedirs(folder_name)
        print(f"📁 Created folder: {folder_name}")
    
    output_filename = os.path.join(folder_name, OUTPUT_FILENAME)
    
    driver = None
    try:
        driver = setup_driver(pincode)
        
        print("🌐 Navigating to Amazon homepage...")
        driver.get("https://www.amazon.in")
        time.sleep(3)
        
        if not set_delivery_pincode(driver, pincode):
            print("⚠️  Continuing without pincode setting...")
        
        print("🔍 Beginning scraping with configured pincode...")
        all_products = scrape_all_pages(driver, BASE_URL, TOTAL_PAGES)
        
        print(f"\n📊 SCRAPING COMPLETED FOR PINCODE {pincode}!")
        print(f"📦 Total UNIQUE products: {len(all_products)}")
        
        products_with_prices = sum(1 for p in all_products if p['price'] not in ["Not available", "Error"] and "₹" in str(p['price']))
        price_availability_rate = (products_with_prices / len(all_products)) * 100 if all_products else 0
        print(f"💰 Products with prices: {products_with_prices}/{len(all_products)} ({price_availability_rate:.1f}%)")
        
        save_to_csv(all_products, output_filename)
        
        if all_products:
            print(f"\n📋 Sample of unique products for pincode {pincode}:")
            for i, product in enumerate(all_products[:3], 1):
                price_status = product['price'] if product['price'] not in ["Not available", "Error"] else "No price available"
                print(f"{i}. {product['name'][:50]}... | Price: {price_status}")
        else:
            print("❌ No products were scraped.")
        
    except Exception as e:
        print(f"💥 Critical error for pincode {pincode}: {str(e)}")
        
    finally:
        if driver:
            driver.quit()
            print(f"🔚 Browser closed for pincode {pincode}")

def main():
    """Main function - runs scrapers for both pincodes in parallel"""
    print("🚀 STARTING PARALLEL AMAZON SCRAPER FOR MULTIPLE PINCODES")
    print(f"📍 Target Pincodes: {PINCODES}")
    print(f"📚 Total Pages: {TOTAL_PAGES}")
    print(f"🌐 Base URL: {BASE_URL}")
    print(f"💾 Output Filename: {OUTPUT_FILENAME}")
    print(f"👻 Headless Mode: {HEADLESS_MODE}")
    print(f"🌐 Multiple Browsers: {USE_DIFFERENT_BROWSERS}")
    
    threads = []
    
    for pincode in PINCODES:
        thread = threading.Thread(target=scrape_for_pincode, args=(pincode,))
        threads.append(thread)
        thread.start()
        print(f"🧵 Started thread for pincode: {pincode}")
        time.sleep(2)
    
    for thread in threads:
        thread.join()
    
    print(f"\n🎉 ALL PINCODE SCRAPING COMPLETED!")
    print(f"📁 Results saved in folders:")
    for pincode in PINCODES:
        file_path = os.path.join(str(pincode), OUTPUT_FILENAME)
        print(f"   📄 {file_path}")

if __name__ == "__main__":
    main()
