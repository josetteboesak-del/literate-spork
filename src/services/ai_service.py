"""
AI Service for content generation using OpenAI
"""
import logging
from typing import Dict, Optional
import openai
from src.config import ai_config, PROMPTS

logger = logging.getLogger(__name__)


class AIContentGenerator:
    """Service for generating engaging content using AI"""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4"):
        """
        Initialize AI content generator
        
        Args:
            api_key: OpenAI API key
            model: Model to use (gpt-4 recommended, gpt-3.5-turbo available)
        """
        self.api_key = api_key or ai_config.api_key
        self.model = model or ai_config.model
        openai.api_key = self.api_key
        self.temperature = 0.7
        self.max_tokens = 500
    
    def generate_linkedin_post(
        self,
        quote: str,
        author: str,
        brand_voice: str = "professional",
        current_context: str = "",
        target_audience: str = "professionals"
    ) -> str:
        """
        Generate an engaging LinkedIn post from a quote
        
        Args:
            quote: The inspirational quote
            author: Quote author
            brand_voice: The brand's voice style
            current_context: Current affairs/trends context
            target_audience: Target audience description
            
        Returns:
            Generated LinkedIn post content
        """
        try:
            prompt = PROMPTS["content_generation"].format(
                brand_voice=brand_voice,
                target_audience=target_audience,
                current_context=current_context or "No specific current events context",
                quote=quote,
                author=author
            )
            
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert LinkedIn content creator specializing in inspirational and motivational posts that drive engagement and build professional brands."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=self.temperature,
                max_tokens=self.max_tokens
            )
            
            content = response.choices[0].message.content.strip()
            logger.info(f"Successfully generated content ({len(content)} chars)")
            return content
            
        except openai.error.AuthenticationError:
            logger.error("OpenAI authentication failed - check API key")
            return self._generate_fallback_post(quote, author)
        except openai.error.RateLimitError:
            logger.warning("OpenAI rate limit reached, using fallback")
            return self._generate_fallback_post(quote, author)
        except Exception as e:
            logger.error(f"Error generating content: {str(e)}")
            return self._generate_fallback_post(quote, author)
    
    def generate_hashtags(
        self,
        subject: str,
        brand_name: str = "Your Brand",
        max_hashtags: int = 5
    ) -> str:
        """
        Generate relevant hashtags for a post
        
        Args:
            subject: Post subject/topic
            brand_name: Brand name for branded hashtags
            max_hashtags: Maximum number of hashtags
            
        Returns:
            String with hashtags separated by spaces
        """
        try:
            prompt = PROMPTS["hashtag_generation"].format(
                subject=subject,
                brand_name=brand_name,
                max_hashtags=max_hashtags
            )
            
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.5,
                max_tokens=100
            )
            
            hashtags = response.choices[0].message.content.strip()
            logger.info(f"Generated hashtags: {hashtags}")
            return hashtags
            
        except Exception as e:
            logger.error(f"Error generating hashtags: {str(e)}")
            return self._generate_fallback_hashtags()
    
    @staticmethod
    def _generate_fallback_post(quote: str, author: str) -> str:
        """
        Generate a fallback post when AI service fails
        
        Args:
            quote: The inspirational quote
            author: Quote author
            
        Returns:
            Formatted post
        """
        return f""""{quote}"

— {author}

This timeless wisdom reminds us of the importance of staying focused on what matters most. In today's fast-paced world, let's take a moment to reflect on these words and apply them to our professional journey.

What resonates with you about this quote? Share your thoughts in the comments below! 👇"""
    
    @staticmethod
    def _generate_fallback_hashtags() -> str:
        """Return default hashtags when generation fails"""
        return "#Inspiration #Leadership #Growth #Motivation #Mindset"
    
    def improve_content(
        self,
        content: str,
        feedback: str = ""
    ) -> str:
        """
        Improve generated content based on feedback
        
        Args:
            content: Original content
            feedback: Improvement feedback
            
        Returns:
            Improved content
        """
        try:
            prompt = f"""Improve the following LinkedIn post to make it more engaging and impactful.
{f"Feedback: {feedback}" if feedback else ""}

Original post:
{content}

Return the improved post only, no additional text."""
            
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.7,
                max_tokens=self.max_tokens
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            logger.error(f"Error improving content: {str(e)}")
            return content
    
    def validate_content(self, content: str, max_length: int = 1300) -> Dict[str, any]:
        """
        Validate content for LinkedIn posting
        
        Args:
            content: Content to validate
            max_length: Maximum allowed length
            
        Returns:
            Validation result dictionary
        """
        issues = []
        
        if len(content) > max_length:
            issues.append(f"Content exceeds {max_length} character limit ({len(content)} chars)")
        
        if len(content) < 50:
            issues.append("Content is too short (minimum 50 characters)")
        
        if not content.strip():
            issues.append("Content is empty")
        
        # Check for spam indicators
        spam_words = ["click here", "limited time", "buy now"]
        if any(word in content.lower() for word in spam_words):
            issues.append("Content contains potential spam indicators")
        
        return {
            "valid": len(issues) == 0,
            "issues": issues,
            "length": len(content),
            "char_count": max_length - len(content)  # Remaining characters
        }
