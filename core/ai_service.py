import json
import logging
from typing import List, Dict, Any, Optional
from django.conf import settings
from .models import AIConversation, AIMessage, PDFChunk
from .pdf_processor import AITrainingManager
import os
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

class AIService:
    """Handles AI interactions and responses using trained knowledge base"""
    
    def __init__(self):
        self.training_manager = AITrainingManager()
        self.openai_api_key = os.getenv('OPENAI_API_KEY')
        
        if self.openai_api_key:
            try:
                import openai
                openai.api_key = self.openai_api_key
                self.openai_available = True
            except ImportError:
                logger.warning("OpenAI package not installed. Install with: pip install openai")
                self.openai_available = False
        else:
            logger.warning("OpenAI API key not found. Some features may be limited.")
            self.openai_available = False
    
    def generate_response(self, user_message: str, conversation_id: Optional[int] = None, 
                         user_id: Optional[int] = None) -> Dict[str, Any]:
        """
        Generate AI response using knowledge base and conversation history
        """
        try:
            # Get or create conversation
            conversation = self._get_or_create_conversation(conversation_id, user_id)
            
            # Search knowledge base for relevant information
            relevant_chunks = self.training_manager.search_knowledge_base(user_message, top_k=3)
            
            # Get conversation history
            conversation_history = self._get_conversation_history(conversation)
            
            # Generate response
            if self.openai_available and self.openai_api_key:
                response = self._generate_openai_response(user_message, relevant_chunks, conversation_history)
            else:
                response = self._generate_fallback_response(user_message, relevant_chunks)
            
            # Save messages to database
            self._save_messages(conversation, user_message, response['content'], relevant_chunks)
            
            return {
                'response': response['content'],
                'conversation_id': conversation.id,
                'confidence': response.get('confidence', 0.8)
            }
            
        except Exception as e:
            logger.error(f"Error generating AI response: {str(e)}")
            return {
                'response': "I'm sorry, I encountered an error while processing your request. Please try again.",
                'conversation_id': conversation_id,
                'confidence': 0.0
            }
    
    def _get_or_create_conversation(self, conversation_id: Optional[int], user_id: Optional[int]) -> AIConversation:
        """Get existing conversation or create new one"""
        if conversation_id:
            try:
                return AIConversation.objects.get(id=conversation_id)
            except AIConversation.DoesNotExist:
                pass
        
        # Create new conversation
        from django.contrib.auth.models import User
        user = User.objects.get(id=user_id) if user_id else None
        return AIConversation.objects.create(user=user, title="New Conversation")
    
    def _get_conversation_history(self, conversation: AIConversation, max_messages: int = 10) -> List[Dict[str, str]]:
        """Get recent conversation history"""
        messages = conversation.messages.order_by('-timestamp')[:max_messages]
        history = []
        
        for message in reversed(messages):  # Reverse to get chronological order
            history.append({
                'role': message.message_type,
                'content': message.content
            })
        
        return history
    
    def _generate_openai_response(self, user_message: str, relevant_chunks: List, 
                                conversation_history: List[Dict[str, str]]) -> Dict[str, Any]:
        """Generate response using OpenAI API"""
        try:
            import openai
            
            # Prepare context from relevant chunks
            context = self._prepare_context(relevant_chunks)
            
            # Prepare system message
            system_message = self._get_system_prompt(context)
            
            # Prepare messages for OpenAI
            messages = [{"role": "system", "content": system_message}]
            
            # Add conversation history
            for msg in conversation_history[-6:]:  # Last 6 messages
                messages.append({"role": msg['role'], "content": msg['content']})
            
            # Add current user message
            messages.append({"role": "user", "content": user_message})
            
            # Call OpenAI API with higher temperature for more creative rephrasing
            response = openai.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=messages,
                max_tokens=1000,  # Increased to allow for more complete responses
                temperature=0.8,  # Increased for more creative rephrasing
                top_p=0.9,
                presence_penalty=0.1  # Slight penalty to discourage repetition
            )
            
            return {
                'content': response.choices[0].message.content,
                'confidence': 0.9
            }
            
        except Exception as e:
            logger.error(f"OpenAI API error: {str(e)}")
            return self._generate_fallback_response(user_message, relevant_chunks)
    
    def _generate_fallback_response(self, user_message: str, relevant_chunks: List) -> Dict[str, Any]:
        """Generate response without OpenAI API"""
        if not relevant_chunks:
            return {
                'content': "I don't have specific information about that topic in my knowledge base. Could you try rephrasing your question or ask about a different CSIT-related topic?",
                'confidence': 0.3
            }
        # Always use the top chunk if any exist, regardless of score
        best_chunk, similarity_score = relevant_chunks[0]
        
        # Use the full chunk content instead of truncating it
        chunk_content = best_chunk.content
        
        # If the content is very long, use a reasonable portion (1000 characters)
        if len(chunk_content) > 1000:
            # Try to find a sentence boundary near 1000 characters
            end_pos = min(1000, len(chunk_content))
            # Look for sentence endings (.!?) near the 1000 character mark
            for i in range(end_pos-1, max(0, end_pos-100), -1):
                if i < len(chunk_content) and chunk_content[i] in '.!?':
                    end_pos = i + 1
                    break
            chunk_content = chunk_content[:end_pos]
        
        # Create a rephrased response without source attribution
        response = self._summarize_content(chunk_content)
        
        return {
            'content': response,
            'confidence': min(similarity_score, 0.7)  # Slightly lower confidence for fallback
        }
    
    def _prepare_context(self, relevant_chunks: List) -> str:
        """Prepare context from relevant chunks"""
        context_parts = []
        
        for chunk, similarity in relevant_chunks:
            context_parts.append(f"Source: {chunk.book.title} (Page {chunk.page_number})\n")
            context_parts.append(f"Content: {chunk.content}\n")
            context_parts.append(f"Relevance Score: {similarity:.2f}\n")
            context_parts.append("-" * 50 + "\n")
        
        return "\n".join(context_parts)
    
    def _get_system_prompt(self, context: str) -> str:
        """Get system prompt for AI"""
        return f"""You are a helpful AI assistant specialized in CSIT (Computer Science and Information Technology) education. You have access to the following information from CSIT textbooks and materials:

{context}

Instructions:
1. Use the provided context to answer questions accurately
2. If the context doesn't contain relevant information, say so clearly
3. Keep responses concise but informative
4. Focus on CSIT-related topics and academic content
5. If asked about topics not in your knowledge base, suggest related topics you can help with
6. Be helpful and encouraging to students
7. ALWAYS rephrase and rewrite the information from the context in your own words rather than copying directly
8. Ensure your explanations are clear, well-structured, and easy to understand
9. Do not mention or cite the source of your information in your responses
10. Format your responses in a structured way using one of these formats as appropriate:
    - Use bullet points (•) for listing items, steps, or features
    - Use numbered lists (1., 2., 3.) for sequential steps or prioritized items
    - Use tables with markdown format for comparing multiple items or concepts
    - Use clear paragraph breaks to separate different ideas or sections
    - Use bold text for important terms or headings

Remember: You are specifically trained on CSIT curriculum materials, so stick to academic and technical topics related to computer science and information technology. Always present information in a well-formatted, easy-to-read structure."""
    
    def _summarize_content(self, content: str) -> str:
        """Create a comprehensive summary of the content for rephrasing purposes"""
        # Simple implementation - in a real system, this could use more sophisticated NLP
        # This is a placeholder that helps avoid direct copying of content
        
        # Remove any extra whitespace and newlines
        content = ' '.join(content.split())
        
        # Use the full content instead of truncating it
        summary = content
            
        # Add some variation to the phrasing with structured formatting
        prefixes = [
            "Here's information about the topic in a structured format:\n\n",
            "Let me explain about this in an organized way:\n\n",
            "I can provide details on this topic in a structured format:\n\n",
            "Here's what I know about this, organized for better understanding:\n\n",
            "Let me share information regarding this topic in a clear structure:\n\n"
        ]
        
        # Format the content with bullet points for better readability
        # Split content into sentences and format as bullet points
        sentences = content.split('. ')
        if len(sentences) > 2:
            formatted_content = "**Key Points:**\n\n"
            for sentence in sentences[:5]:  # Limit to first 5 sentences to avoid overwhelming
                if sentence and len(sentence) > 10:  # Only include meaningful sentences
                    formatted_content += f"• {sentence.strip()}.\n"
            summary = formatted_content
        else:
            # For short content, use paragraph format
            summary = f"**Summary:**\n\n{content}"
        
        import random
        prefix = random.choice(prefixes)
        
        return prefix + summary
    
    def _save_messages(self, conversation: AIConversation, user_message: str, 
                      ai_response: str, relevant_chunks: List):
        """Save messages to database"""
        # Save user message
        user_msg = AIMessage.objects.create(
            conversation=conversation,
            message_type='user',
            content=user_message
        )
        
        # Save AI response
        ai_msg = AIMessage.objects.create(
            conversation=conversation,
            message_type='assistant',
            content=ai_response
        )
        
        # Link relevant chunks to AI message
        for chunk, _ in relevant_chunks:
            ai_msg.used_sources.add(chunk)
        
        # Update conversation title if it's still default
        if conversation.title == "New Conversation":
            # Use first few words of user message as title
            title = user_message[:50] + "..." if len(user_message) > 50 else user_message
            conversation.title = title
            conversation.save()
    
    def get_conversation_summary(self, conversation_id: int) -> Dict[str, Any]:
        """Get summary of a conversation"""
        try:
            conversation = AIConversation.objects.get(id=conversation_id)
            messages = conversation.messages.all()
            
            return {
                'id': conversation.id,
                'title': conversation.title,
                'created_at': conversation.created_at,
                'message_count': messages.count(),
                'last_message': messages.last().timestamp if messages.exists() else None
            }
        except AIConversation.DoesNotExist:
            return None
    
    def search_conversations(self, user_id: int, query: str = None) -> List[Dict[str, Any]]:
        """Search user's conversations"""
        conversations = AIConversation.objects.filter(user_id=user_id)
        
        if query:
            conversations = conversations.filter(
                messages__content__icontains=query
            ).distinct()
        
        return [self.get_conversation_summary(conv.id) for conv in conversations.order_by('-updated_at')]
    
    def delete_conversation(self, conversation_id: int, user_id: int) -> bool:
        """Delete a conversation"""
        try:
            conversation = AIConversation.objects.get(id=conversation_id, user_id=user_id)
            conversation.delete()
            return True
        except AIConversation.DoesNotExist:
            return False