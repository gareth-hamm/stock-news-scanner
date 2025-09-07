from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import json

db = SQLAlchemy()

class NewsArticle(db.Model):
    __tablename__ = 'news_articles'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.Text, nullable=False)
    content = db.Column(db.Text)
    url = db.Column(db.Text, unique=True)
    source = db.Column(db.String(100), nullable=False)
    source_tier = db.Column(db.Integer, default=3)
    published_at = db.Column(db.DateTime)
    scraped_at = db.Column(db.DateTime, default=datetime.utcnow)
    sentiment_score = db.Column(db.Float)
    sentiment_label = db.Column(db.String(20))
    relevance_score = db.Column(db.Float)
    keywords = db.Column(db.Text)  # JSON array of keywords
    mentioned_tickers = db.Column(db.Text)  # JSON array of stock symbols
    
    # Relationship to stock mentions
    stock_mentions = db.relationship('StockMention', backref='article', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<NewsArticle {self.title[:50]}...>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'content': self.content,
            'url': self.url,
            'source': self.source,
            'source_tier': self.source_tier,
            'published_at': self.published_at.isoformat() if self.published_at else None,
            'scraped_at': self.scraped_at.isoformat() if self.scraped_at else None,
            'sentiment_score': self.sentiment_score,
            'sentiment_label': self.sentiment_label,
            'relevance_score': self.relevance_score,
            'keywords': json.loads(self.keywords) if self.keywords else [],
            'mentioned_tickers': json.loads(self.mentioned_tickers) if self.mentioned_tickers else []
        }

class StockMention(db.Model):
    __tablename__ = 'stock_mentions'
    
    id = db.Column(db.Integer, primary_key=True)
    article_id = db.Column(db.Integer, db.ForeignKey('news_articles.id'), nullable=False)
    ticker_symbol = db.Column(db.String(10), nullable=False)
    company_name = db.Column(db.String(200))
    mention_count = db.Column(db.Integer, default=1)
    context_sentiment = db.Column(db.Float)
    
    def __repr__(self):
        return f'<StockMention {self.ticker_symbol}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'article_id': self.article_id,
            'ticker_symbol': self.ticker_symbol,
            'company_name': self.company_name,
            'mention_count': self.mention_count,
            'context_sentiment': self.context_sentiment
        }

class SocialPost(db.Model):
    __tablename__ = 'social_posts'
    
    id = db.Column(db.Integer, primary_key=True)
    platform = db.Column(db.String(20), nullable=False)  # 'reddit', 'twitter'
    post_id = db.Column(db.String(100), unique=True)
    title = db.Column(db.Text)
    content = db.Column(db.Text)
    author = db.Column(db.String(100))
    score = db.Column(db.Integer)  # upvotes, likes, etc.
    comments_count = db.Column(db.Integer)
    url = db.Column(db.Text)
    subreddit = db.Column(db.String(100))  # for Reddit posts
    posted_at = db.Column(db.DateTime)
    scraped_at = db.Column(db.DateTime, default=datetime.utcnow)
    sentiment_score = db.Column(db.Float)
    sentiment_label = db.Column(db.String(20))
    mentioned_tickers = db.Column(db.Text)  # JSON array
    
    def __repr__(self):
        return f'<SocialPost {self.platform}:{self.post_id}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'platform': self.platform,
            'post_id': self.post_id,
            'title': self.title,
            'content': self.content,
            'author': self.author,
            'score': self.score,
            'comments_count': self.comments_count,
            'url': self.url,
            'subreddit': self.subreddit,
            'posted_at': self.posted_at.isoformat() if self.posted_at else None,
            'scraped_at': self.scraped_at.isoformat() if self.scraped_at else None,
            'sentiment_score': self.sentiment_score,
            'sentiment_label': self.sentiment_label,
            'mentioned_tickers': json.loads(self.mentioned_tickers) if self.mentioned_tickers else []
        }

class StockData(db.Model):
    __tablename__ = 'stock_data'
    
    id = db.Column(db.Integer, primary_key=True)
    ticker_symbol = db.Column(db.String(10), nullable=False)
    company_name = db.Column(db.String(200))
    price = db.Column(db.Float)
    volume = db.Column(db.BigInteger)
    market_cap = db.Column(db.BigInteger)
    pe_ratio = db.Column(db.Float)
    day_change_percent = db.Column(db.Float)
    recorded_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<StockData {self.ticker_symbol}:{self.price}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'ticker_symbol': self.ticker_symbol,
            'company_name': self.company_name,
            'price': self.price,
            'volume': self.volume,
            'market_cap': self.market_cap,
            'pe_ratio': self.pe_ratio,
            'day_change_percent': self.day_change_percent,
            'recorded_at': self.recorded_at.isoformat() if self.recorded_at else None
        }

class Alert(db.Model):
    __tablename__ = 'alerts'
    
    id = db.Column(db.Integer, primary_key=True)
    ticker_symbol = db.Column(db.String(10), nullable=False)
    alert_type = db.Column(db.String(50))  # 'high_sentiment', 'volume_spike', 'price_movement'
    severity = db.Column(db.String(20))  # 'low', 'medium', 'high'
    message = db.Column(db.Text)
    triggered_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    def __repr__(self):
        return f'<Alert {self.ticker_symbol}:{self.alert_type}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'ticker_symbol': self.ticker_symbol,
            'alert_type': self.alert_type,
            'severity': self.severity,
            'message': self.message,
            'triggered_at': self.triggered_at.isoformat() if self.triggered_at else None,
            'is_active': self.is_active
        }

class ScanLog(db.Model):
    __tablename__ = 'scan_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    scan_type = db.Column(db.String(20))  # 'news', 'reddit', 'twitter'
    status = db.Column(db.String(20))  # 'success', 'error', 'partial'
    articles_found = db.Column(db.Integer, default=0)
    errors_count = db.Column(db.Integer, default=0)
    execution_time = db.Column(db.Float)  # in seconds
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime, default=datetime.utcnow)
    error_details = db.Column(db.Text)
    
    def __repr__(self):
        return f'<ScanLog {self.scan_type}:{self.status}>'
    
    def to_dict(self):
        return {
            'id': self.id,
            'scan_type': self.scan_type,
            'status': self.status,
            'articles_found': self.articles_found,
            'errors_count': self.errors_count,
            'execution_time': self.execution_time,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'error_details': self.error_details
        }

