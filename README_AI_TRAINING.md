# AI Training with CSIT Book PDFs

This guide explains how to train the AI assistant with CSIT (Computer Science and Information Technology) book PDFs in your CSIT GOD platform.

## Overview

The AI training system consists of several components:

1. **PDF Processing** - Extracts text from PDF files and chunks it for processing
2. **Embedding Generation** - Creates vector embeddings for semantic search
3. **Knowledge Base** - Stores processed content for AI responses
4. **Training Management** - Handles the complete training pipeline

## Prerequisites

### 1. Install Dependencies

First, install the required Python packages:

```bash
pip install -r requirements.txt
```

### 2. Environment Setup

Create a `.env` file in your project root with your OpenAI API key (optional but recommended):

```env
OPENAI_API_KEY=your_openai_api_key_here
```

## How to Train the AI

### Method 1: Using Django Admin Interface

1. **Upload PDF Books**
   - Go to `/admin-panel/` in your browser
   - Navigate to the Books section
   - Upload your CSIT PDF books with proper titles and subjects

2. **Train Individual Books**
   - In the admin panel, find the book you want to train
   - Click on the book to view details
   - Use the training interface to process the book

3. **Monitor Training Status**
   - Check the processing status of each book
   - View generated chunks and embeddings
   - Monitor training sessions

### Method 2: Using Command Line

#### View Available Books
```bash
python manage.py train_ai
```

#### Train a Specific Book
```bash
python manage.py train_ai --book-id 1
```

#### Train All Unprocessed Books
```bash
python manage.py train_ai --all
```

#### Retrain All Books (Including Processed Ones)
```bash
python manage.py train_ai --all --force
```

#### Train with Custom User
```bash
python manage.py train_ai --all --user your_username
```

### Method 3: Using API Endpoints

#### Get Training Status
```bash
curl -X GET "http://localhost:8000/api/ai/training/status/" \
  -H "Authorization: Bearer your_token"
```

#### Train a Book via API
```bash
curl -X POST "http://localhost:8000/api/ai/training/train-book/" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer your_token" \
  -d '{"book_id": 1}'
```

## Training Process

### Step 1: PDF Text Extraction
- The system extracts text from each page of the PDF
- Text is cleaned and normalized
- Special characters and formatting are handled

### Step 2: Text Chunking
- Large text is split into manageable chunks (default: 1000 characters)
- Chunks overlap to maintain context (default: 200 characters)
- Chunks are stored in the database with page numbers

### Step 3: Embedding Generation
- Each text chunk is converted to a vector embedding
- Uses the `all-MiniLM-L6-v2` model for semantic understanding
- Embeddings enable similarity search for relevant content

### Step 4: Knowledge Base Storage
- Chunks and embeddings are stored in the database
- Links are maintained between chunks and source books
- Training sessions are tracked for monitoring

## AI Response Generation

### How It Works
1. **User Query Processing** - User asks a question
2. **Semantic Search** - System finds relevant chunks from knowledge base
3. **Context Preparation** - Relevant information is prepared for AI
4. **Response Generation** - AI generates response using context
5. **Source Attribution** - Response includes source book and page numbers

### Response Types
- **With OpenAI API**: More sophisticated responses with better context understanding
- **Fallback Mode**: Basic responses using the most relevant chunk when OpenAI is unavailable

## Monitoring and Management

### Training Dashboard
Access the training dashboard at `/ai-training-dashboard/` to:
- View training statistics
- Monitor book processing status
- Track training sessions
- Manage the knowledge base

### Database Models

#### PDFChunk
- Stores processed text chunks
- Links to source books
- Contains vector embeddings
- Tracks page numbers and chunk indices

#### AITrainingSession
- Records training sessions
- Tracks processing statistics
- Stores error messages
- Links to trained books

#### AIConversation & AIMessage
- Stores user conversations
- Links responses to source chunks
- Enables conversation history

## Best Practices

### PDF Quality
- Use high-quality, text-based PDFs (not scanned images)
- Ensure proper text extraction
- Avoid heavily formatted documents

### Training Strategy
- Start with core CSIT textbooks
- Train books by subject/semester
- Monitor processing success rates
- Retrain if content is updated

### Performance Optimization
- Process books during off-peak hours
- Monitor memory usage during training
- Use appropriate chunk sizes for your content
- Consider batch processing for multiple books

## Troubleshooting

### Common Issues

#### PDF Processing Fails
- Check if PDF is text-based (not scanned)
- Verify file permissions
- Ensure sufficient disk space

#### Embedding Generation Fails
- Check internet connection (for model download)
- Verify sufficient RAM
- Monitor for memory leaks

#### Training Session Errors
- Check database connectivity
- Verify user permissions
- Review error logs

### Debug Commands

#### Check Training Status
```bash
python manage.py train_ai
```

#### View Database Content
```python
from core.models import Book, PDFChunk, AITrainingSession
print(f"Total books: {Book.objects.count()}")
print(f"Processed books: {Book.objects.filter(is_processed=True).count()}")
print(f"Total chunks: {PDFChunk.objects.count()}")
```

#### Test Knowledge Base Search
```python
from core.pdf_processor import AITrainingManager
manager = AITrainingManager()
results = manager.search_knowledge_base("What is object-oriented programming?")
for chunk, score in results:
    print(f"Score: {score:.3f} - {chunk.book.title} (Page {chunk.page_number})")
```

## API Documentation

### Chat API
- **Endpoint**: `/api/ai/chat/`
- **Method**: POST
- **Body**: `{"message": "user question", "conversation_id": 123}`

### Training Status API
- **Endpoint**: `/api/ai/training/status/`
- **Method**: GET
- **Response**: Training statistics and recent sessions

### Knowledge Base Search API
- **Endpoint**: `/api/ai/knowledge-base/`
- **Method**: GET
- **Query**: `?query=your search term`

## Security Considerations

- Ensure proper authentication for training endpoints
- Validate uploaded PDF files
- Monitor API usage and rate limiting
- Secure OpenAI API keys
- Regular backup of training data

## Future Enhancements

- Support for more document formats (DOCX, TXT)
- Advanced text preprocessing
- Custom embedding models
- Training data versioning
- Automated retraining schedules
- Performance analytics

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review error logs
3. Test with sample PDFs
4. Contact the development team

---

**Note**: This AI training system is designed specifically for CSIT educational content. For best results, use textbooks and educational materials related to computer science and information technology. 