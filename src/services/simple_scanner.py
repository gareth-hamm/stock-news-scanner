import requests
import json
import re
from datetime import datetime, timedelta
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SimpleNewsScanner:
    def __init__(self):
        self.positive_keywords = [
            'beat', 'exceed', 'strong', 'growth', 'profit', 'gain', 'rise', 'surge',
            'breakthrough', 'success', 'bullish', 'upgrade', 'buy', 'outperform',
            'revenue growth', 'earnings beat', 'positive outlook', 'expansion'
        ]
        
        self.negative_keywords = [
            'miss', 'decline', 'fall', 'drop', 'loss', 'lawsuit', 'investigation',
            'bearish', 'downgrade', 'sell', 'underperform', 'bankruptcy', 'fraud',
            'scandal', 'recession', 'crisis', 'warning', 'cut', 'layoffs'
        ]
        
        # Common stock ticker patterns
        self.ticker_pattern = re.compile(r'\b[A-Z]{1,5}\b')
        
        # Known stock tickers for validation
        self.known_tickers = {
            'AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA', 'META', 'NVDA', 'NFLX',
            'AMD', 'INTC', 'CRM', 'ORCL', 'ADBE', 'PYPL', 'UBER', 'LYFT',
            'SPOT', 'TWTR', 'SNAP', 'PINS', 'SQ', 'ROKU', 'ZM', 'DOCU',
            'SHOP', 'WORK', 'CRWD', 'OKTA', 'SNOW', 'PLTR', 'COIN', 'HOOD'
        }
    
    def simple_sentiment_analysis(self, text):
        """
        Simple keyword-based sentiment analysis.
        Returns sentiment score between -1.0 and 1.0.
        """
        if not text:
            return 0.0
        
        text_lower = text.lower()
        positive_count = sum(1 for keyword in self.positive_keywords if keyword in text_lower)
        negative_count = sum(1 for keyword in self.negative_keywords if keyword in text_lower)
        
        total_keywords = positive_count + negative_count
        if total_keywords == 0:
            return 0.0
        
        # Calculate sentiment score
        sentiment_score = (positive_count - negative_count) / total_keywords
        
        # Normalize to -1.0 to 1.0 range
        return max(-1.0, min(1.0, sentiment_score))
    
    def get_sentiment_label(self, score):
        """Convert sentiment score to label."""
        if score > 0.1:
            return 'positive'
        elif score < -0.1:
            return 'negative'
        else:
            return 'neutral'
    
    def extract_stock_tickers(self, text):
        """Extract potential stock tickers from text."""
        if not text:
            return []
        
        # Find all potential tickers
        potential_tickers = self.ticker_pattern.findall(text.upper())
        
        # Filter out common words and validate against known tickers
        valid_tickers = []
        common_words = {'THE', 'AND', 'FOR', 'ARE', 'BUT', 'NOT', 'YOU', 'ALL', 'CAN', 'HER', 'WAS', 'ONE', 'OUR', 'HAD', 'BY', 'UP', 'DO', 'NO', 'IF', 'MY', 'NOW', 'OR', 'AS', 'OF', 'TO', 'IN', 'IT', 'ON', 'BE', 'AT'}
        
        for ticker in potential_tickers:
            if len(ticker) >= 2 and ticker not in common_words:
                # Prioritize known tickers
                if ticker in self.known_tickers:
                    valid_tickers.append(ticker)
                elif len(ticker) <= 4:  # Most stock tickers are 4 characters or less
                    valid_tickers.append(ticker)
        
        return list(set(valid_tickers))  # Remove duplicates
    
    def scan_reddit_posts(self, subreddits=None, limit=50):
        """
        Simulate Reddit scanning with sample data.
        In production, this would connect to Reddit API.
        """
        if subreddits is None:
            subreddits = ['stocks', 'investing', 'SecurityAnalysis']
        
        # Sample data for demonstration
        sample_posts = [
            {
                'title': 'AAPL beats earnings expectations with strong iPhone sales',
                'content': 'Apple reported quarterly earnings that beat analyst expectations. Strong iPhone 15 sales drove revenue growth of 15% year-over-year.',
                'author': 'investor123',
                'subreddit': 'stocks',
                'score': 245,
                'comments_count': 67,
                'url': 'https://reddit.com/r/stocks/sample1',
                'posted_at': datetime.utcnow() - timedelta(hours=2)
            },
            {
                'title': 'TSLA faces investigation over autopilot safety concerns',
                'content': 'Tesla stock drops 5% after NHTSA announces investigation into autopilot system following recent accidents.',
                'author': 'newsreader',
                'subreddit': 'investing',
                'score': 189,
                'comments_count': 134,
                'url': 'https://reddit.com/r/investing/sample2',
                'posted_at': datetime.utcnow() - timedelta(hours=1)
            },
            {
                'title': 'NVDA continues AI chip dominance with new partnerships',
                'content': 'NVIDIA announces major partnerships with cloud providers. Strong demand for AI chips expected to drive growth.',
                'author': 'techanalyst',
                'subreddit': 'SecurityAnalysis',
                'score': 312,
                'comments_count': 89,
                'url': 'https://reddit.com/r/SecurityAnalysis/sample3',
                'posted_at': datetime.utcnow() - timedelta(minutes=30)
            },
            {
                'title': 'Market outlook: Tech stocks showing strength',
                'content': 'Analysis of current market trends shows tech sector outperforming. MSFT, GOOGL, and AMZN all showing positive momentum.',
                'author': 'marketwatcher',
                'subreddit': 'stocks',
                'score': 156,
                'comments_count': 45,
                'url': 'https://reddit.com/r/stocks/sample4',
                'posted_at': datetime.utcnow() - timedelta(minutes=45)
            }
        ]
        
        processed_posts = []
        
        for post in sample_posts[:limit]:
            # Combine title and content for analysis
            full_text = f"{post['title']} {post['content']}"
            
            # Perform sentiment analysis
            sentiment_score = self.simple_sentiment_analysis(full_text)
            sentiment_label = self.get_sentiment_label(sentiment_score)
            
            # Extract stock tickers
            mentioned_tickers = self.extract_stock_tickers(full_text)
            
            processed_post = {
                'platform': 'reddit',
                'post_id': f"reddit_{hash(post['url'])}",
                'title': post['title'],
                'content': post['content'],
                'author': post['author'],
                'subreddit': post['subreddit'],
                'score': post['score'],
                'comments_count': post['comments_count'],
                'url': post['url'],
                'posted_at': post['posted_at'],
                'sentiment_score': sentiment_score,
                'sentiment_label': sentiment_label,
                'mentioned_tickers': mentioned_tickers
            }
            
            processed_posts.append(processed_post)
        
        logger.info(f"Processed {len(processed_posts)} posts from subreddits: {subreddits}")
        return processed_posts
    
    def get_trending_stocks(self, posts):
        """Calculate trending stocks based on mentions and sentiment."""
        ticker_stats = {}
        
        for post in posts:
            for ticker in post.get('mentioned_tickers', []):
                if ticker not in ticker_stats:
                    ticker_stats[ticker] = {
                        'mentions': 0,
                        'total_sentiment': 0.0,
                        'positive_mentions': 0,
                        'negative_mentions': 0,
                        'neutral_mentions': 0
                    }
                
                stats = ticker_stats[ticker]
                stats['mentions'] += 1
                stats['total_sentiment'] += post.get('sentiment_score', 0.0)
                
                sentiment_label = post.get('sentiment_label', 'neutral')
                if sentiment_label == 'positive':
                    stats['positive_mentions'] += 1
                elif sentiment_label == 'negative':
                    stats['negative_mentions'] += 1
                else:
                    stats['neutral_mentions'] += 1
        
        # Calculate trending scores and format results
        trending_stocks = []
        for ticker, stats in ticker_stats.items():
            if stats['mentions'] > 0:
                average_sentiment = stats['total_sentiment'] / stats['mentions']
                # Trending score combines mentions and sentiment
                trending_score = stats['mentions'] * (1 + abs(average_sentiment))
                
                trending_stocks.append({
                    'ticker': ticker,
                    'mentions': stats['mentions'],
                    'average_sentiment': average_sentiment,
                    'positive_mentions': stats['positive_mentions'],
                    'negative_mentions': stats['negative_mentions'],
                    'neutral_mentions': stats['neutral_mentions'],
                    'trending_score': round(trending_score, 2)
                })
        
        # Sort by trending score
        trending_stocks.sort(key=lambda x: x['trending_score'], reverse=True)
        return trending_stocks

