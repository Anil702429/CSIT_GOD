import re
import os
from typing import List, Dict, Tuple
import logging
from django.conf import settings
from .models import Book, PDFChunk
import json
import numpy as np

logger = logging.getLogger(__name__)

class PDFProcessor:
    """Handles PDF text extraction and chunking for AI training"""
    
    def __init__(self, chunk_size: int = 1000, overlap: int = 200):
        self.chunk_size = chunk_size
        self.overlap = overlap
        
    def extract_text_from_pdf(self, pdf_path: str) -> Dict[int, str]:
        """
        Extract text from PDF file, organized by page number
        """
        try:
            from PyPDF2 import PdfReader
            pages_text = {}
            reader = PdfReader(pdf_path)
            for i, page in enumerate(reader.pages, start=1):
                text = page.extract_text() or ""
                pages_text[i] = text
            logger.info(f"Extracted text from {len(pages_text)} pages in {pdf_path}")
            return pages_text
        except Exception as e:
            logger.error(f"Error extracting text from PDF {pdf_path}: {str(e)}")
            raise
    
    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize extracted text
        """
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove special characters that might interfere with processing
        text = re.sub(r'[^\w\s\.\,\;\:\!\?\-\(\)\[\]\{\}]', '', text)
        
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
    
    def process_book(self, book: Book) -> bool:
        """
        Process a book PDF and create chunks for AI training
        """
        try:
            # Update book status
            book.processing_status = 'processing'
            book.save()
            
            # Get PDF file path
            pdf_path = book.file.path
            
            # Extract text from PDF
            pages_text = self.extract_text_from_pdf(pdf_path)
            
            # Process each page
            total_chunks = 0
            for page_num, page_text in pages_text.items():
                # Chunk the page text
                chunks = self.chunk_text(page_text)
                
                # Create PDFChunk objects
                for chunk_index, chunk_content in enumerate(chunks):
                    PDFChunk.objects.create(
                        book=book,
                        content=chunk_content,
                        page_number=page_num,
                        chunk_index=chunk_index
                    )
                    total_chunks += 1
            
            # Update book status
            book.is_processed = True
            book.processing_status = 'completed'
            book.save()
            
            logger.info(f"Successfully processed book '{book.title}' - {total_chunks} chunks created")
            return True
            
        except Exception as e:
            logger.error(f"Error processing book '{book.title}': {str(e)}")
            book.processing_status = 'failed'
            book.save()
            return False

class EmbeddingGenerator:
    """Handles generation and storage of text embeddings for semantic search"""
    
    def __init__(self, model_name: str = 'all-MiniLM-L6-v2'):
        self.model_name = model_name
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(model_name)
            self.use_semantic = True
            import faiss
            self.faiss = faiss
        except ImportError:
            self.model = None
            self.use_semantic = False
            self.faiss = None
            logger.warning("sentence-transformers or faiss not installed. Using simple hash fallback.")
    
    def generate_embedding(self, text: str) -> bytes:
        """
        Generate a semantic embedding for the text, or fallback to hash.
        """
        if self.use_semantic and self.model:
            emb = self.model.encode([text])[0]
            return emb.astype(np.float32).tobytes()
        else:
            import hashlib
            return hashlib.md5(text.lower().encode()).digest()
    
    def generate_embeddings_for_chunks(self, chunks: List[PDFChunk]) -> bool:
        """
        Generate embeddings for multiple PDF chunks
        """
        try:
            for chunk in chunks:
                if not chunk.embedding:
                    embedding = self.generate_embedding(chunk.content)
                    chunk.embedding = embedding
                    chunk.save()
            logger.info(f"Generated embeddings for {len(chunks)} chunks")
            return True
        except Exception as e:
            logger.error(f"Error generating embeddings: {str(e)}")
            return False
    
    def find_similar_chunks(self, query: str, chunks: List[PDFChunk], top_k: int = 5) -> List[Tuple[PDFChunk, float]]:
        """
        Find chunks most similar to a query using semantic search (or fallback)
        """
        try:
            logger.info(f"find_similar_chunks called with query: {query}")
            if self.use_semantic and self.model and self.faiss:
                # Prepare embeddings
                chunk_embs = []
                chunk_list = []
                for chunk in chunks:
                    if chunk.embedding:
                        emb = np.frombuffer(chunk.embedding, dtype=np.float32)
                        chunk_embs.append(emb)
                        chunk_list.append(chunk)
                if not chunk_embs:
                    return []
                chunk_embs = np.stack(chunk_embs)
                # Build FAISS index
                index = self.faiss.IndexFlatL2(chunk_embs.shape[1])
                index.add(chunk_embs)
                # Query embedding
                query_emb = self.model.encode([query])[0].astype(np.float32).reshape(1, -1)
                D, I = index.search(query_emb, top_k)
                results = []
                for idx, dist in zip(I[0], D[0]):
                    if idx < len(chunk_list):
                        # Convert L2 distance to similarity (smaller is better)
                        similarity = 1 / (1 + dist)
                        results.append((chunk_list[idx], float(similarity)))
                for chunk, score in results:
                    logger.info(f"Matched chunk (semantic score={score:.2f}): {chunk.content[:100]}")
                return results
            else:
                # Fallback: use previous word overlap logic
                query_lower = query.lower().strip()
                similarities = []
                query_words = set(query_lower.split())
                is_definition_query = query_lower.startswith('define ') or query_lower.startswith('what is ')
                main_term = ''
                if is_definition_query:
                    main_term = query_lower.replace('define ', '').replace('what is ', '').strip()
                for chunk in chunks:
                    chunk_text = chunk.content.lower()
                    chunk_words = set(chunk_text.split())
                    overlap = len(chunk_words.intersection(query_words)) if query_words else 0
                    similarity = overlap / len(query_words) if query_words else 0
                    boost = 0
                    if is_definition_query and main_term:
                        if f'a {main_term} is' in chunk_text or f'{main_term} is' in chunk_text:
                            boost = 1.0
                        elif main_term in chunk_text:
                            boost = 0.5
                    if query_lower in chunk_text:
                        boost = max(boost, 0.7)
                    final_score = similarity + boost
                    similarities.append((chunk, final_score))
                similarities.sort(key=lambda x: x[1], reverse=True)
                for chunk, score in similarities[:top_k]:
                    logger.info(f"Matched chunk (score={score:.2f}): {chunk.content[:100]}")
                return similarities[:top_k]
        except Exception as e:
            logger.error(f"Error in similarity search: {str(e)}", exc_info=True)
            return []

class AITrainingManager:
    """Manages the complete AI training pipeline"""
    
    def __init__(self):
        self.pdf_processor = PDFProcessor()
        self.embedding_generator = EmbeddingGenerator()
        
        # Import WebScraper only when needed to avoid circular imports
        self._web_scraper = None
        
    def train_with_book(self, book: Book) -> bool:
        """
        Complete training pipeline for a single book
        """
        try:
            # Step 1: Process PDF and create chunks
            if not self.pdf_processor.process_book(book):
                return False
            
            # Step 2: Generate embeddings for all chunks
            chunks = PDFChunk.objects.filter(book=book)
            if not self.embedding_generator.generate_embeddings_for_chunks(chunks):
                return False
            
            logger.info(f"Successfully completed AI training for book '{book.title}'")
            return True
            
        except Exception as e:
            logger.error(f"Error in AI training pipeline for book '{book.title}': {str(e)}")
            return False
    
    def train_with_multiple_books(self, books: List[Book]) -> Dict[str, bool]:
        """
        Train AI with multiple books
        """
        results = {}
        
        for book in books:
            results[book.title] = self.train_with_book(book)
            
        return results
    
    def search_knowledge_base(self, query: str, top_k: int = 5) -> List[Tuple[PDFChunk, float]]:
        """
        Search the knowledge base for relevant information
        """
        # Get all processed chunks
        chunks = PDFChunk.objects.filter(book__is_processed=True)
        
        return self.embedding_generator.find_similar_chunks(query, chunks, top_k)
    
    def get_web_scraper(self):
        """
        Lazy-load the WebScraper to avoid circular imports
        """
        if self._web_scraper is None:
            from .web_scraper import WebScraper
            self._web_scraper = WebScraper()
        return self._web_scraper
    
    def train_with_url(self, url: str, title: str = None) -> bool:
        """
        Complete training pipeline for a single URL
        """
        try:
            web_scraper = self.get_web_scraper()
            
            # Step 1: Create a virtual book and process URL
            book = web_scraper.create_virtual_book_from_url(url, title)
            if not book:
                return False
                
            if not web_scraper.process_url(url, book):
                return False
            
            # Step 2: Generate embeddings for all chunks
            chunks = PDFChunk.objects.filter(book=book)
            if not self.embedding_generator.generate_embeddings_for_chunks(chunks):
                return False
            
            logger.info(f"Successfully completed AI training for URL '{url}'")
            return True
            
        except Exception as e:
            logger.error(f"Error in AI training pipeline for URL '{url}': {str(e)}")
            return False