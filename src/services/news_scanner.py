import requests
import json
import re
import sys
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from textblob import TextBlob
import logging

# Add the Manus API client path
sys.path.append('/opt/.manus/.sandbox-runtime')
from data_api import ApiClient

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class NewsScanner:
    def __init__(self):
        self.api_client = ApiClient()
        self.stock_keywords = [
            'earnings', 'dividend', 'merger', 'acquisition', 'IPO', 'buyback', 'split',
            'revenue', 'profit', 'loss', 'guidance', 'forecast', 'outlook',
            'FDA approval', 'patent', 'lawsuit', 'regulation', 'partnership', 'contract',
            'CEO', 'CFO', 'resignation', 'appointment', 'leadership',
            'launch', 'recall', 'breakthrough', 'innovation', 'expansion'
        ]
        
        self.positive_indicators = [
            'beat expectations', 'strong growth', 'record high', 'breakthrough', 'approved',
            'surge', 'rally', 'bullish', 'upgrade', 'outperform'
        ]
        
        self.negative_indicators = [
            'miss', 'decline', 'lawsuit', 'investigation', 'recall', 'bankruptcy',
            'plunge', 'crash', 'bearish', 'downgrade', 'underperform'
        ]
        
        # Common stock ticker pattern
        self.ticker_pattern = re.compile(r'\b[A-Z]{1,5}\b')
        
        # Source credibility weights
        self.source_weights = {
            'reuters': 1.0, 'bloomberg': 1.0, 'wsj': 1.0, 'financial times': 1.0,
            'cnbc': 0.8, 'marketwatch': 0.8, 'yahoo finance': 0.8, 'seeking alpha': 0.8,
            'reddit': 0.6, 'twitter': 0.6,
            'default': 0.4
        }

    def analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """Analyze sentiment of text using TextBlob and custom financial indicators."""
        if not text:
            return {'score': 0.0, 'label': 'neutral'}
        
        # Basic sentiment analysis
        blob = TextBlob(text.lower())
        base_sentiment = blob.sentiment.polarity
        
        # Adjust based on financial indicators
        positive_count = sum(1 for indicator in self.positive_indicators if indicator in text.lower())
        negative_count = sum(1 for indicator in self.negative_indicators if indicator in text.lower())
        
        # Weight adjustment
        indicator_adjustment = (positive_count - negative_count) * 0.2
        final_sentiment = base_sentiment + indicator_adjustment
        
        # Clamp to [-1, 1] range
        final_sentiment = max(-1.0, min(1.0, final_sentiment))
        
        # Determine label
        if final_sentiment > 0.1:
            label = 'positive'
        elif final_sentiment < -0.1:
            label = 'negative'
        else:
            label = 'neutral'
        
        return {
            'score': final_sentiment,
            'label': label,
            'positive_indicators': positive_count,
            'negative_indicators': negative_count
        }

    def extract_tickers(self, text: str) -> List[str]:
        """Extract potential stock tickers from text."""
        if not text:
            return []
        
        # Find potential tickers
        potential_tickers = self.ticker_pattern.findall(text.upper())
        
        # Filter out common words that aren't tickers
        common_words = {
            'THE', 'AND', 'FOR', 'ARE', 'BUT', 'NOT', 'YOU', 'ALL', 'CAN', 'HER', 
            'WAS', 'ONE', 'OUR', 'HAD', 'BY', 'UP', 'DO', 'NO', 'IF', 'TO', 'MY', 
            'IS', 'AT', 'AS', 'WE', 'ON', 'BE', 'OR', 'AN', 'WILL', 'SO', 'IT', 
            'OF', 'IN', 'HE', 'HAS', 'HIS', 'SHE', 'US', 'AM', 'WHO', 'OIL', 
            'GAS', 'NEW', 'GET', 'NOW', 'OLD', 'SEE', 'HIM', 'TWO', 'HOW', 'ITS', 
            'DID', 'YES', 'LET', 'PUT', 'TOO', 'USE', 'MAY', 'SAY', 'TRY', 'WAY', 
            'BOY', 'CEO', 'CFO', 'IPO', 'FDA', 'SEC', 'NYSE', 'NASDAQ'
        }
        
        # Filter out common words and keep only potential stock tickers
        filtered_tickers = [ticker for ticker in potential_tickers 
                          if ticker not in common_words and len(ticker) <= 5]
        
        return list(set(filtered_tickers))  # Remove duplicates

    def get_source_weight(self, source: str) -> float:
        """Get credibility weight for a news source."""
        source_lower = source.lower()
        for key, weight in self.source_weights.items():
            if key in source_lower:
                return weight
        return self.source_weights['default']

    def scan_reddit_posts(self, subreddits: List[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Scan Reddit posts from financial subreddits."""
        if subreddits is None:
            subreddits = ['stocks', 'investing', 'SecurityAnalysis', 'StockMarket', 'ValueInvesting']
        
        all_posts = []
        
        for subreddit in subreddits:
            try:
                logger.info(f"Scanning r/{subreddit}")
                response = self.api_client.call_api('Reddit/AccessAPI', query={
                    'subreddit': subreddit,
                    'limit': str(limit)
                })
                
                if response and response.get('success') and response.get('posts'):
                    posts = response['posts']
                    
                    for post_wrapper in posts:
                        post_data = post_wrapper.get('data', {})
                        
                        # Extract relevant information
                        title = post_data.get('title', '')
                        content = post_data.get('selftext', '')
                        combined_text = f"{title} {content}"
                        
                        # Analyze sentiment
                        sentiment = self.analyze_sentiment(combined_text)
                        
                        # Extract tickers
                        tickers = self.extract_tickers(combined_text)
                        
                        # Only include posts that mention stock tickers or financial keywords
                        has_financial_content = (
                            tickers or 
                            any(keyword in combined_text.lower() for keyword in self.stock_keywords)
                        )
                        
                        if has_financial_content:
                            post_info = {
                                'platform': 'reddit',
                                'post_id': post_data.get('id'),
                                'title': title,
                                'content': content,
                                'author': post_data.get('author'),
                                'score': post_data.get('score', 0),
                                'comments_count': post_data.get('num_comments', 0),
                                'url': f"https://reddit.com{post_data.get('permalink', '')}",
                                'subreddit': subreddit,
                                'posted_at': datetime.fromtimestamp(post_data.get('created_utc', 0)),
                                'sentiment_score': sentiment['score'],
                                'sentiment_label': sentiment['label'],
                                'mentioned_tickers': tickers,
                                'source_weight': self.get_source_weight('reddit')
                            }
                            all_posts.append(post_info)
                
            except Exception as e:
                logger.error(f"Error scanning r/{subreddit}: {str(e)}")
                continue
        
        return all_posts

    def get_stock_data(self, symbol: str) -> Dict[str, Any]:
        """Get current stock data for a symbol."""
        try:
            response = self.api_client.call_api('YahooFinance/get_stock_chart', query={
                'symbol': symbol,
                'region': 'US',
                'interval': '1d',
                'range': '1d'
            })
            
            if response and 'chart' in response and 'result' in response['chart']:
                result = response['chart']['result'][0]
                meta = result['meta']
                
                return {
                    'ticker_symbol': symbol,
                    'company_name': meta.get('longName', ''),
                    'price': meta.get('regularMarketPrice', 0),
                    'volume': meta.get('regularMarketVolume', 0),
                    'market_cap': meta.get('marketCap', 0),
                    'pe_ratio': meta.get('trailingPE', 0),
                    'day_change_percent': meta.get('regularMarketChangePercent', 0)
                }
        except Exception as e:
            logger.error(f"Error getting stock data for {symbol}: {str(e)}")
        
        return {}

    def calculate_relevance_score(self, text: str, tickers: List[str]) -> float:
        """Calculate how relevant the text is to stock market movements."""
        if not text:
            return 0.0
        
        text_lower = text.lower()
        score = 0.0
        
        # Base score for having stock tickers
        if tickers:
            score += 0.3
        
        # Score for financial keywords
        keyword_count = sum(1 for keyword in self.stock_keywords if keyword in text_lower)
        score += min(keyword_count * 0.1, 0.4)
        
        # Score for sentiment indicators
        indicator_count = sum(1 for indicator in self.positive_indicators + self.negative_indicators 
                            if indicator in text_lower)
        score += min(indicator_count * 0.1, 0.3)
        
        return min(score, 1.0)

    def process_news_batch(self, news_items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Process a batch of news items with sentiment analysis and ticker extraction."""
        processed_items = []
        
        for item in news_items:
            try:
                # Combine title and content for analysis
                title = item.get('title', '')
                content = item.get('content', '')
                combined_text = f"{title} {content}"
                
                # Analyze sentiment
                sentiment = self.analyze_sentiment(combined_text)
                
                # Extract tickers
                tickers = self.extract_tickers(combined_text)
                
                # Calculate relevance score
                relevance = self.calculate_relevance_score(combined_text, tickers)
                
                # Only include items with some relevance to stock market
                if relevance > 0.2:
                    processed_item = {
                        **item,
                        'sentiment_score': sentiment['score'],
                        'sentiment_label': sentiment['label'],
                        'mentioned_tickers': tickers,
                        'relevance_score': relevance,
                        'keywords': [kw for kw in self.stock_keywords if kw in combined_text.lower()],
                        'source_weight': self.get_source_weight(item.get('source', ''))
                    }
                    processed_items.append(processed_item)
                    
            except Exception as e:
                logger.error(f"Error processing news item: {str(e)}")
                continue
        
        return processed_items

