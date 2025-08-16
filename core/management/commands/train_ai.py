from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth.models import User
from core.models import Book, AITrainingSession
from core.pdf_processor import AITrainingManager
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Train AI with PDF books from the database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--book-id',
            type=int,
            help='Train with a specific book ID',
        )
        parser.add_argument(
            '--all',
            action='store_true',
            help='Train with all unprocessed books',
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
            help='Force retraining of already processed books',
        )

    def handle(self, *args, **options):
        try:
            # Get user for training sessions
            try:
                user = User.objects.get(username=options['user'])
            except User.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'User "{options["user"]}" not found. Creating admin user...')
                )
                user = User.objects.create_superuser(
                    username='admin',
                    email='admin@example.com',
                    password='admin123'
                )
                self.stdout.write(
                    self.style.SUCCESS(f'Created admin user: {user.username}')
                )

            training_manager = AITrainingManager()
            
            if options['book_id']:
                # Train specific book
                try:
                    book = Book.objects.get(id=options['book_id'])
                    self.train_single_book(book, user, training_manager, options['force'])
                except Book.DoesNotExist:
                    raise CommandError(f'Book with ID {options["book_id"]} not found')
                    
            elif options['all']:
                # Train all books
                books = Book.objects.all()
                if not options['force']:
                    books = books.filter(is_processed=False)
                
                if not books.exists():
                    self.stdout.write(
                        self.style.WARNING('No books to train. Use --force to retrain processed books.')
                    )
                    return
                
                self.train_multiple_books(books, user, training_manager)
                
            else:
                # Show available books
                self.show_available_books()
                
        except Exception as e:
            logger.error(f'Error in train_ai command: {str(e)}')
            raise CommandError(f'Training failed: {str(e)}')

    def train_single_book(self, book, user, training_manager, force=False):
        """Train a single book"""
        if book.is_processed and not force:
            self.stdout.write(
                self.style.WARNING(f'Book "{book.title}" is already processed. Use --force to retrain.')
            )
            return
        
        self.stdout.write(f'Training book: {book.title}')
        
        # Create training session
        session = AITrainingSession.objects.create(
            title=f"CLI Training: {book.title}",
            description=f"Training session for {book.title}",
            created_by=user
        )
        session.books.add(book)
        
        # Start training
        success = training_manager.train_with_book(book)
        
        if success:
            session.status = 'completed'
            session.total_chunks_processed = book.chunks.count()
            session.total_embeddings_created = book.chunks.exclude(embedding__isnull=True).count()
            self.stdout.write(
                self.style.SUCCESS(f'Successfully trained book "{book.title}"')
            )
        else:
            session.status = 'failed'
            session.error_message = "Training failed"
            self.stdout.write(
                self.style.ERROR(f'Failed to train book "{book.title}"')
            )
        
        session.save()

    def train_multiple_books(self, books, user, training_manager):
        """Train multiple books"""
        total_books = books.count()
        self.stdout.write(f'Starting training for {total_books} books...')
        
        success_count = 0
        failed_count = 0
        
        for i, book in enumerate(books, 1):
            self.stdout.write(f'[{i}/{total_books}] Training: {book.title}')
            
            try:
                # Create training session
                session = AITrainingSession.objects.create(
                    title=f"Batch Training: {book.title}",
                    description=f"Batch training session for {book.title}",
                    created_by=user
                )
                session.books.add(book)
                
                # Train book
                success = training_manager.train_with_book(book)
                
                if success:
                    session.status = 'completed'
                    session.total_chunks_processed = book.chunks.count()
                    session.total_embeddings_created = book.chunks.exclude(embedding__isnull=True).count()
                    success_count += 1
                    self.stdout.write(
                        self.style.SUCCESS(f'✓ Successfully trained "{book.title}"')
                    )
                else:
                    session.status = 'failed'
                    session.error_message = "Training failed"
                    failed_count += 1
                    self.stdout.write(
                        self.style.ERROR(f'✗ Failed to train "{book.title}"')
                    )
                
                session.save()
                
            except Exception as e:
                failed_count += 1
                self.stdout.write(
                    self.style.ERROR(f'✗ Error training "{book.title}": {str(e)}')
                )
        
        # Summary
        self.stdout.write('\n' + '='*50)
        self.stdout.write('TRAINING SUMMARY')
        self.stdout.write('='*50)
        self.stdout.write(f'Total books: {total_books}')
        self.stdout.write(f'Successful: {success_count}')
        self.stdout.write(f'Failed: {failed_count}')
        
        if success_count > 0:
            self.stdout.write(
                self.style.SUCCESS(f'Successfully trained {success_count} books!')
            )
        
        if failed_count > 0:
            self.stdout.write(
                self.style.ERROR(f'{failed_count} books failed to train.')
            )

    def show_available_books(self):
        """Show available books for training"""
        books = Book.objects.all()
        
        if not books.exists():
            self.stdout.write(
                self.style.WARNING('No books found in the database.')
            )
            return
        
        self.stdout.write('Available books for training:')
        self.stdout.write('-' * 80)
        self.stdout.write(f'{"ID":<5} {"Title":<40} {"Subject":<20} {"Status":<15}')
        self.stdout.write('-' * 80)
        
        for book in books:
            status = 'Processed' if book.is_processed else 'Pending'
            status_color = 'SUCCESS' if book.is_processed else 'WARNING'
            
            self.stdout.write(
                f'{book.id:<5} {book.title[:39]:<40} {str(book.subject)[:19]:<20} {status:<15}'
            )
        
        self.stdout.write('\nTo train a specific book:')
        self.stdout.write('  python manage.py train_ai --book-id <ID>')
        self.stdout.write('\nTo train all unprocessed books:')
        self.stdout.write('  python manage.py train_ai --all')
        self.stdout.write('\nTo retrain all books (including processed ones):')
        self.stdout.write('  python manage.py train_ai --all --force') 