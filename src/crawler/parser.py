"""HTML parser for extracting book data from web pages"""
from typing import Optional, List, Dict, Any
from bs4 import BeautifulSoup
from urllib.parse import urljoin

from src.utils.helpers import (
    parse_price, parse_rating, parse_number_of_reviews,
    parse_availability, create_absolute_url
)
from src.utils.logger import logger


class BookParser:
    """Parser for extracting book information from HTML"""
    
    def __init__(self, base_url: str):
        self.base_url = base_url
    
    def parse_book_listing_page(self, html: str) -> tuple[List[str], Optional[str]]:
        """
        Parse book listing page to extract book URLs and next page URL
        
        Args:
            html: HTML content of listing page
            
        Returns:
            Tuple of (list of book URLs, next page URL or None)
        """
        soup = BeautifulSoup(html, 'lxml')
        book_urls = []
        
        # Extract book URLs from the listing
        articles = soup.find_all('article', class_='product_pod')
        for article in articles:
            h3 = article.find('h3')
            if h3:
                a = h3.find('a')
                if a and a.get('href'):
                    # Convert relative URL to absolute
                    book_url = urljoin(self.base_url, a['href'])
                    book_urls.append(book_url)
        
        # Find next page URL
        next_url = None
        next_button = soup.find('li', class_='next')
        if next_button:
            a = next_button.find('a')
            if a and a.get('href'):
                next_url = urljoin(self.base_url, a['href'])
        
        logger.debug(f"Parsed {len(book_urls)} book URLs from listing page")
        return book_urls, next_url
    
    def parse_book_detail_page(self, html: str, source_url: str) -> Optional[Dict[str, Any]]:
        """
        Parse book detail page to extract all book information
        
        Args:
            html: HTML content of book detail page
            source_url: URL of the book page
            
        Returns:
            Dictionary of book data or None if parsing fails
        """
        try:
            soup = BeautifulSoup(html, 'lxml')
            
            # Extract book name
            name_tag = soup.find('h1')
            name = name_tag.text.strip() if name_tag else "Unknown"
            
            # Extract description
            description = None
            product_desc = soup.find('div', id='product_description')
            if product_desc:
                desc_p = product_desc.find_next_sibling('p')
                if desc_p:
                    description = desc_p.text.strip()
            
            # Extract category
            breadcrumb = soup.find('ul', class_='breadcrumb')
            category = "Unknown"
            if breadcrumb:
                category_links = breadcrumb.find_all('a')
                if len(category_links) >= 3:
                    category = category_links[2].text.strip()
            
            # Extract product information table
            table = soup.find('table', class_='table-striped')
            price_excl_tax = 0.0
            price_incl_tax = 0.0
            availability = "Unknown"
            num_reviews = 0
            
            if table:
                rows = table.find_all('tr')
                for row in rows:
                    th = row.find('th')
                    td = row.find('td')
                    if th and td:
                        header = th.text.strip()
                        value = td.text.strip()
                        
                        if header == 'Price (excl. tax)':
                            price_excl_tax = parse_price(value)
                        elif header == 'Price (incl. tax)':
                            price_incl_tax = parse_price(value)
                        elif header == 'Availability':
                            availability = value
                        elif header == 'Number of reviews':
                            num_reviews = parse_number_of_reviews(value)
            
            # Extract rating
            rating = 0
            rating_p = soup.find('p', class_='star-rating')
            if rating_p:
                rating_class = rating_p.get('class', [])
                if len(rating_class) >= 2:
                    rating = parse_rating(' '.join(rating_class))
            
            # Extract image URL
            image_url = ""
            image_div = soup.find('div', class_='item active')
            if image_div:
                img = image_div.find('img')
                if img and img.get('src'):
                    image_url = urljoin(source_url, img['src'])
            
            book_data = {
                'name': name,
                'description': description,
                'category': category,
                'price_excl_tax': price_excl_tax,
                'price_incl_tax': price_incl_tax,
                'availability': availability,
                'num_reviews': num_reviews,
                'image_url': image_url,
                'rating': rating,
                'source_url': source_url
            }
            
            logger.debug(f"Successfully parsed book: {name}")
            return book_data
            
        except Exception as e:
            logger.error(f"Error parsing book detail page {source_url}: {e}")
            return None
    
    def get_all_categories(self, html: str) -> List[tuple[str, str]]:
        """
        Extract all available categories from homepage
        
        Args:
            html: HTML content of homepage
            
        Returns:
            List of tuples (category_name, category_url)
        """
        soup = BeautifulSoup(html, 'lxml')
        categories = []
        
        category_div = soup.find('div', class_='side_categories')
        if category_div:
            category_list = category_div.find('ul')
            if category_list:
                links = category_list.find_all('a')
                for link in links[1:]:  # Skip first "Books" link
                    name = link.text.strip()
                    url = urljoin(self.base_url, link.get('href', ''))
                    if name and url:
                        categories.append((name, url))
        
        logger.debug(f"Found {len(categories)} categories")
        return categories

