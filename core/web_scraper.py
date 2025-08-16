import requests
import logging
import re
import os
from typing import List, Dict, Tuple, Optional
from bs4 import BeautifulSoup
from django.conf import settings
from .models import Book, PDFChunk
import json
import numpy as np
from urllib.parse import urlparse

logger = logging.getLogger(__name__)  

class WebScraper:
    """Handles web scraping and content extraction for AI training"""
    
    def __init__(self, chunk_size: int = 1000, overlap: int = 200):
        self.chunk_size = chunk_size
        self.overlap = overlap
        
    def extract_text_from_url(self, url: str) -> Dict[int, str]:
        """
        Extract text from a web page, organized by section
        """
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            response = requests.get(url, headers=headers)
            response.raise_for_status()  # Raise exception for 4XX/5XX responses
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Remove script and style elements
            for script in soup(["script", "style"]):
                script.extract()
            
            # Extract main content based on GeeksforGeeks structure
            main_content = soup.find('article') or soup.find('div', class_='article-body') or soup.find('div', class_='content')
            
            if not main_content:
                logger.warning(f"Could not find main content in {url}")
                return {1: soup.get_text()}
            
            # Extract title
            title = soup.find('h1')
            title_text = title.get_text() if title else "Untitled"
            
            # Extract content by sections
            sections = {}
            section_num = 1
            
            # Add title as first section
            sections[section_num] = title_text
            section_num += 1
            
            # Extract paragraphs and headers
            content_elements = main_content.find_all(['p', 'h2', 'h3', 'pre', 'ul', 'ol'])
            current_section = ""
            
            for element in content_elements:
                if element.name in ['h2', 'h3'] and current_section:
                    # Save previous section
                    sections[section_num] = current_section
                    section_num += 1
                    current_section = element.get_text() + "\n"
                else:
                    current_section += element.get_text() + "\n"
            
            # Add the last section
            if current_section:
                sections[section_num] = current_section
            
            logger.info(f"Extracted text from {len(sections)} sections in {url}")
            return sections
            
        except Exception as e:
            logger.error(f"Error extracting text from URL {url}: {str(e)}")
            raise
    
    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize extracted text
        """
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters that might interfere with processing
        text = re.sub(r'[^\w\s\.\\\/\,\;\:\!\?\-\(\)\[\]\{\}]', '', text)
        
        # Normalize line breaks
        text = text.replace('\n', ' ').replace('\r', ' ')
        
        # Remove multiple spaces
        text = re.sub(r' +', ' ', text)
        
        return text.strip()
    
    def chunk_text(self, text: str, chunk_size: int = None, overlap: int = None) -> List[str]:
        """
        Split text into overlapping chunks
        """
        if chunk_size is None:
            chunk_size = self.chunk_size
        if overlap is None:
            overlap = self.overlap
            
        chunks = []
        start = 0
        
        while start < len(text):
            end = start + chunk_size
            
            # If this isn't the last chunk, try to break at a sentence boundary
            if end < len(text):
                # Look for sentence endings within the last 100 characters
                search_start = max(start + chunk_size - 100, start)
                sentence_end = text.rfind('.', search_start, end)
                if sentence_end > start + chunk_size // 2:  # Only break if we find a reasonable sentence end
                    end = sentence_end + 1
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            # Move start position, accounting for overlap
            start = end - overlap
            if start >= len(text):
                break
                
        return chunks
    
    def create_virtual_book_from_url(self, url: str, title: str = None) -> Optional[Book]:
        """
        Create a virtual book from a website URL
        """
        try:
            # Parse URL to get domain
            parsed_url = urlparse(url)
            domain = parsed_url.netloc
            
            # Create a title if not provided
            if not title:
                title = f"Web Content: {domain}"
            
            # Create a virtual book
            book = Book.objects.create(
                title=title,
                author=domain,
                subject="Web Content",
                semester=1,  # Default semester
                description=f"Content scraped from {url}",
                is_processed=False,
                processing_status='pending',
                file=None  # No physical file
            )
            
            return book
            
        except Exception as e:
            logger.error(f"Error creating virtual book from URL {url}: {str(e)}")
            return None
    
    def process_url(self, url: str, book: Book = None, title: str = None) -> bool:
        """
        Process a website URL and create chunks for AI training
        """
        try:
            # Create a virtual book if not provided
            if not book:
                book = self.create_virtual_book_from_url(url, title)
                if not book:
                    return False
            
            # Update book status
            book.processing_status = 'processing'
            book.save()
            
            # Extract text from URL
            sections_text = self.extract_text_from_url(url)
            
            # Process each section
            total_chunks = 0
            for section_num, section_text in sections_text.items():
                # Clean the text
                cleaned_text = self._clean_text(section_text)
                
                # Chunk the section text
                chunks = self.chunk_text(cleaned_text)
                
                # Create PDFChunk objects
                for chunk_index, chunk_content in enumerate(chunks):
                    PDFChunk.objects.create(
                        book=book,
                        content=chunk_content,
                        page_number=section_num,  # Use section number as page number
                        chunk_index=chunk_index
                    )
                    total_chunks += 1
            
            # Update book status
            book.is_processed = True
            book.processing_status = 'completed'
            book.save()
            
            logger.info(f"Successfully processed URL '{url}' - {total_chunks} chunks created")
            return True
            
        except Exception as e:
            logger.error(f"Error processing URL '{url}': {str(e)}")
            if book:
                book.processing_status = 'failed'
                book.save()
            return False