import requests
import os
import hashlib
from urllib.parse import urlparse
from typing import List
import mimetypes
from datetime import datetime
import time

def calculate_file_hash(content: bytes) -> str:
    """Calculate SHA-256 hash of content."""
    return hashlib.sha256(content).hexdigest()

def is_valid_image_content_type(content_type: str) -> bool:
    """Check if content type is a valid image type."""
    valid_image_types = [
        'image/jpeg', 'image/png', 'image/gif', 
        'image/bmp', 'image/webp', 'image/tiff'
    ]
    return content_type.lower() in valid_image_types

def generate_unique_filename(url: str, existing_hashes: set, download_dir: str) -> str:
    """Generate a unique filename from URL or timestamp."""
    parsed_url = urlparse(url)
    filename = os.path.basename(parsed_url.path)
    
    # If no filename or invalid extension, generate one
    if not filename or len(filename.split('.')) < 2:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"downloaded_image_{timestamp}.jpg"
    
    # Ensure unique filename
    base, ext = os.path.splitext(filename)
    counter = 1
    while os.path.exists(os.path.join(download_dir, filename)):
        filename = f"{base}_{counter}{ext}"
        counter += 1
    
    return filename

def fetch_images(urls: List[str], download_dir: str = "Fetched_Images", max_retries: int = 3) -> None:
    """
    Fetch multiple images from URLs with safety checks, duplicate prevention, and retry logic.
    
    Args:
        urls: List of image URLs to download
        download_dir: Directory to save downloaded images
        max_retries: Maximum number of retry attempts for failed requests
    """
    print("Welcome to the Ubuntu Image Fetcher")
    print("A tool for mindfully collecting images from the web\n")
    # Set download directory relative to script location
    script_dir = os.path.dirname(os.path.abspath(__file__))
    download_dir = os.path.join(script_dir, "Fetched_Images")
    
    # Create directory if it doesn't exist
    os.makedirs(download_dir, exist_ok=True)
    
    # Set to store file hashes for duplicate checking
    existing_hashes = set()
    for file in os.listdir(download_dir):
        file_path = os.path.join(download_dir, file)
        if os.path.isfile(file_path):
            with open(file_path, 'rb') as f:
                existing_hashes.add(calculate_file_hash(f.read()))
    
    # Create a session to persist cookies
    session = requests.Session()
    
    # Configure headers to mimic a real browser
    headers = {
        'User-Agent': 'Mozilla/5.0 (Ubuntu; Linux x86_64; rv:94.0) Gecko/20100101 Firefox/94.0',
        'Accept': 'image/*,text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Referer': 'https://www.freeimages.com/'  # Add referer for sites like freeimages.com
    }
    session.headers.update(headers)
    
    for url in urls:
        retries = 0
        while retries < max_retries:
            try:
                # Validate URL
                if not url.startswith(('http://', 'https://')):
                    print(f"✗ Skipping invalid URL: {url}")
                    break
                
                # Fetch the image
                response = session.get(url, timeout=10, stream=True, allow_redirects=True)
                response.raise_for_status()
                
                # Check content type
                content_type = response.headers.get('content-type', '')
                if not is_valid_image_content_type(content_type):
                    print(f"✗ Skipping non-image content from {url}: {content_type}")
                    break
                
             
                # Check content disposition for filename
                content_disposition = response.headers.get('content-disposition', '')
                filename = None
                if 'filename=' in content_disposition.lower():
                    filename = content_disposition.split('filename=')[-1].strip('"\'')
                
                # Generate filename if not provided
                if not filename:
                    filename = generate_unique_filename(url, existing_hashes, download_dir)
                
                filepath = os.path.join(download_dir, filename)
                
                # Check for duplicates
                content = response.content
                content_hash = calculate_file_hash(content)
                if content_hash in existing_hashes:
                    print(f"✗ Skipping duplicate image: {url}")
                    break
                
                # Save the image
                with open(filepath, 'wb') as f:
                    f.write(content)
                
                # Add hash to set
                existing_hashes.add(content_hash)
                
                print(f"✓ Successfully fetched: {filename}")
                print(f"✓ Image saved to {filepath}")
                print("Connection strengthened. Community enriched.\n")
                break
                
            except requests.exceptions.HTTPError as e:
                if e.response.status_code == 403:
                    print(f"✗ 403 Forbidden error for {url}: Access denied by server")
                    if retries < max_retries - 1:
                        print(f"Retrying ({retries + 1}/{max_retries}) after 2 seconds...")
                        time.sleep(2)
                        retries += 1
                        continue
                    else:
                        print(f"✗ Max retries reached for {url}. Possible solutions:")
                        print("  - Check if the URL requires authentication or a premium account")
                        print("  - Verify the URL is correct and accessible")
                        print("  - Try accessing the site manually in a browser to check restrictions")
                else:
                    print(f"✗ HTTP error for {url}: {e}")
                break
            except requests.exceptions.Timeout:
                print(f"✗ Timeout error for {url}")
                break
            except requests.exceptions.ConnectionError:
                print(f"✗ Connection error for {url}")
                break
            except requests.exceptions.RequestException as e:
                print(f"✗ Request error for {url}: {e}")
                break
            except IOError as e:
                print(f"✗ Error saving file from {url}: {e}")
                break
    
    session.close()

def main():
    # Get URLs from user
    print("Enter image URLs (one per line, press Enter twice to finish):")
    urls = []
    while True:
        url = input()
        if url.strip() == "":
            break
        urls.append(url.strip())
    
    if not urls:
        print("✗ No URLs provided. Exiting.")
        return
    
    fetch_images(urls)

if __name__ == "__main__":
    main()