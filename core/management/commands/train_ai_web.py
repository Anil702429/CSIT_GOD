from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import User
from core.models import Book, AITrainingSession
from core.web_scraper import WebScraper
from core.pdf_processor import EmbeddingGenerator
import logging
import time

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Train AI with content from websites'

    def add_arguments(self, parser):
        parser.add_argument(
            '--url',
            type=str,
            help='URL to scrape and train with',
            required=True
        )
        parser.add_argument(
            '--title',
            type=str,
            help='Title for the virtual book created from the URL',
        )
        parser.add_argument(
            '--user',
            type=str,
            default='admin',
            help='Username for creating training sessions (default: admin)',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force retraining of already processed content',
        )

    def handle(self, *args, **options):
        url = options['url']
        title = options['title']
        username = options['user']
        force = options['force']
        
        # Validate URL
        if not url.startswith('http'):
            self.stderr.write(self.style.ERROR(f"Invalid URL: {url}. URL must start with http:// or https://"))
            return
        
        # Get user
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            self.stderr.write(self.style.ERROR(f"User '{username}' does not exist"))
            return
        
        # Check if URL has already been processed
        existing_book = None
        if not force:
            existing_books = Book.objects.filter(description__contains=url, is_processed=True)
            if existing_books.exists():
                existing_book = existing_books.first()
                self.stdout.write(self.style.WARNING(f"URL '{url}' has already been processed as '{existing_book.title}'"))
                self.stdout.write(self.style.WARNING("Use --force to reprocess"))
                return
        
        # Create training session
        session_title = f"Web Training: {title or url}"
        session = AITrainingSession.objects.create(
            title=session_title,
            status='started',
            created_by=user
        )
        
        self.stdout.write(self.style.SUCCESS(f"Starting web content training for {url}"))
        
        # Initialize web scraper
        web_scraper = WebScraper()
        embedding_generator = EmbeddingGenerator()
        
        start_time = time.time()
        
        # Process URL
        try:
            # Create or get book
            if force and existing_book:
                book = existing_book
                # Delete existing chunks
                book.chunks.all().delete()
                book.is_processed = False
                book.processing_status = 'pending'
                book.save()
                self.stdout.write(self.style.SUCCESS(f"Reprocessing existing book: {book.title}"))
            else:
                book = web_scraper.create_virtual_book_from_url(url, title)
                if not book:
                    raise CommandError(f"Failed to create virtual book for URL: {url}")
                self.stdout.write(self.style.SUCCESS(f"Created virtual book: {book.title}"))
            
            # Process URL
            self.stdout.write(self.style.SUCCESS(f"Processing content from {url}..."))
            success = web_scraper.process_url(url, book)
            
            if not success:
                session.status = 'failed'
                session.save()
                self.stderr.write(self.style.ERROR(f"Failed to process URL: {url}"))
                return
            
            # Generate embeddings
            self.stdout.write(self.style.SUCCESS(f"Generating embeddings for chunks..."))
            chunks = book.chunks.all()
            success = embedding_generator.generate_embeddings_for_chunks(chunks)
            
            if not success:
                session.status = 'failed'
                session.save()
                self.stderr.write(self.style.ERROR(f"Failed to generate embeddings for URL: {url}"))
                return
            
            # Update session
            session.status = 'completed'
            session.total_chunks_processed = chunks.count()
            session.total_embeddings_created = chunks.exclude(embedding__isnull=True).count()
            session.completed_at = time.time()
            session.save()
            
            elapsed_time = time.time() - start_time
            self.stdout.write(self.style.SUCCESS(f"Successfully trained AI with content from {url}"))
            self.stdout.write(self.style.SUCCESS(f"Processed {session.total_chunks_processed} chunks and created {session.total_embeddings_created} embeddings"))
            self.stdout.write(self.style.SUCCESS(f"Time taken: {elapsed_time:.2f} seconds"))
            
        except Exception as e:
            session.status = 'failed'
            session.save()
            self.stderr.write(self.style.ERROR(f"Error training with URL {url}: {str(e)}"))