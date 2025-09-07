from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta
import json
import logging
from src.models.news import db, NewsArticle, StockMention, SocialPost, StockData, Alert, ScanLog
from src.services.news_scanner import NewsScanner

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

news_bp = Blueprint('news', __name__)
scanner = NewsScanner()

@news_bp.route('/scan/reddit', methods=['POST'])
def scan_reddit():
    """Trigger Reddit scanning for financial posts."""
    try:
        data = request.get_json() or {}
        subreddits = data.get('subreddits', ['stocks', 'investing', 'SecurityAnalysis'])
        limit = data.get('limit', 50)
        
        # Start scan log
        scan_log = ScanLog(
            scan_type='reddit',
            status='running',
            started_at=datetime.utcnow()
        )
        db.session.add(scan_log)
        db.session.commit()
        
        start_time = datetime.utcnow()
        
        # Scan Reddit posts
        posts = scanner.scan_reddit_posts(subreddits=subreddits, limit=limit)
        
        # Save posts to database
        saved_count = 0
        errors_count = 0
        
        for post_data in posts:
            try:
                # Check if post already exists
                existing_post = SocialPost.query.filter_by(
                    platform='reddit',
                    post_id=post_data['post_id']
                ).first()
                
                if not existing_post:
                    social_post = SocialPost(
                        platform=post_data['platform'],
                        post_id=post_data['post_id'],
                        title=post_data['title'],
                        content=post_data['content'],
                        author=post_data['author'],
                        score=post_data['score'],
                        comments_count=post_data['comments_count'],
                        url=post_data['url'],
                        subreddit=post_data['subreddit'],
                        posted_at=post_data['posted_at'],
                        sentiment_score=post_data['sentiment_score'],
                        sentiment_label=post_data['sentiment_label'],
                        mentioned_tickers=json.dumps(post_data['mentioned_tickers'])
                    )
                    db.session.add(social_post)
                    saved_count += 1
                    
            except Exception as e:
                logger.error(f"Error saving post {post_data.get('post_id')}: {str(e)}")
                errors_count += 1
                continue
        
        # Commit all posts
        db.session.commit()
        
        # Update scan log
        end_time = datetime.utcnow()
        execution_time = (end_time - start_time).total_seconds()
        
        scan_log.status = 'success' if errors_count == 0 else 'partial'
        scan_log.articles_found = saved_count
        scan_log.errors_count = errors_count
        scan_log.execution_time = execution_time
        scan_log.completed_at = end_time
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Scanned {len(posts)} posts, saved {saved_count} new posts',
            'scan_id': scan_log.id,
            'execution_time': execution_time,
            'errors': errors_count
        })
        
    except Exception as e:
        logger.error(f"Error in Reddit scan: {str(e)}")
        
        # Update scan log with error
        if 'scan_log' in locals():
            scan_log.status = 'error'
            scan_log.error_details = str(e)
            scan_log.completed_at = datetime.utcnow()
            db.session.commit()
        
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@news_bp.route('/scan/status', methods=['GET'])
def get_scan_status():
    """Get current scanning status and recent logs."""
    try:
        # Get recent scan logs
        recent_logs = ScanLog.query.order_by(ScanLog.completed_at.desc()).limit(10).all()
        
        # Get running scans
        running_scans = ScanLog.query.filter_by(status='running').all()
        
        return jsonify({
            'success': True,
            'running_scans': len(running_scans),
            'recent_logs': [log.to_dict() for log in recent_logs]
        })
        
    except Exception as e:
        logger.error(f"Error getting scan status: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@news_bp.route('/posts', methods=['GET'])
def get_posts():
    """Get social media posts with filtering options."""
    try:
        # Get query parameters
        platform = request.args.get('platform')
        ticker = request.args.get('ticker')
        sentiment = request.args.get('sentiment')
        limit = int(request.args.get('limit', 50))
        offset = int(request.args.get('offset', 0))
        
        # Build query
        query = SocialPost.query
        
        if platform:
            query = query.filter(SocialPost.platform == platform)
        
        if ticker:
            query = query.filter(SocialPost.mentioned_tickers.contains(f'"{ticker}"'))
        
        if sentiment:
            query = query.filter(SocialPost.sentiment_label == sentiment)
        
        # Order by scraped time and apply pagination
        posts = query.order_by(SocialPost.scraped_at.desc()).offset(offset).limit(limit).all()
        
        return jsonify({
            'success': True,
            'posts': [post.to_dict() for post in posts],
            'count': len(posts)
        })
        
    except Exception as e:
        logger.error(f"Error getting posts: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@news_bp.route('/sentiment/<ticker>', methods=['GET'])
def get_sentiment_for_ticker(ticker):
    """Get sentiment analysis for a specific ticker."""
    try:
        # Get time range
        hours = int(request.args.get('hours', 24))
        since = datetime.utcnow() - timedelta(hours=hours)
        
        # Get posts mentioning the ticker
        posts = SocialPost.query.filter(
            SocialPost.mentioned_tickers.contains(f'"{ticker}"'),
            SocialPost.scraped_at >= since
        ).all()
        
        if not posts:
            return jsonify({
                'success': True,
                'ticker': ticker,
                'sentiment_summary': {
                    'average_score': 0,
                    'total_posts': 0,
                    'positive_posts': 0,
                    'negative_posts': 0,
                    'neutral_posts': 0
                }
            })
        
        # Calculate sentiment metrics
        sentiment_scores = [post.sentiment_score for post in posts if post.sentiment_score is not None]
        average_score = sum(sentiment_scores) / len(sentiment_scores) if sentiment_scores else 0
        
        positive_posts = len([p for p in posts if p.sentiment_label == 'positive'])
        negative_posts = len([p for p in posts if p.sentiment_label == 'negative'])
        neutral_posts = len([p for p in posts if p.sentiment_label == 'neutral'])
        
        return jsonify({
            'success': True,
            'ticker': ticker,
            'sentiment_summary': {
                'average_score': round(average_score, 3),
                'total_posts': len(posts),
                'positive_posts': positive_posts,
                'negative_posts': negative_posts,
                'neutral_posts': neutral_posts
            },
            'recent_posts': [post.to_dict() for post in posts[:10]]
        })
        
    except Exception as e:
        logger.error(f"Error getting sentiment for {ticker}: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@news_bp.route('/trending', methods=['GET'])
def get_trending_stocks():
    """Get trending stocks based on mention frequency and sentiment."""
    try:
        # Get time range
        hours = int(request.args.get('hours', 24))
        since = datetime.utcnow() - timedelta(hours=hours)
        
        # Get all posts from the time range
        posts = SocialPost.query.filter(SocialPost.scraped_at >= since).all()
        
        # Count ticker mentions and calculate sentiment
        ticker_stats = {}
        
        for post in posts:
            if post.mentioned_tickers:
                try:
                    tickers = json.loads(post.mentioned_tickers)
                    for ticker in tickers:
                        if ticker not in ticker_stats:
                            ticker_stats[ticker] = {
                                'mentions': 0,
                                'sentiment_scores': [],
                                'positive_count': 0,
                                'negative_count': 0
                            }
                        
                        ticker_stats[ticker]['mentions'] += 1
                        
                        if post.sentiment_score is not None:
                            ticker_stats[ticker]['sentiment_scores'].append(post.sentiment_score)
                        
                        if post.sentiment_label == 'positive':
                            ticker_stats[ticker]['positive_count'] += 1
                        elif post.sentiment_label == 'negative':
                            ticker_stats[ticker]['negative_count'] += 1
                            
                except json.JSONDecodeError:
                    continue
        
        # Calculate trending scores and format results
        trending_stocks = []
        
        for ticker, stats in ticker_stats.items():
            if stats['mentions'] >= 3:  # Minimum mentions threshold
                avg_sentiment = (sum(stats['sentiment_scores']) / len(stats['sentiment_scores']) 
                               if stats['sentiment_scores'] else 0)
                
                # Trending score based on mentions and sentiment
                trending_score = stats['mentions'] * (1 + abs(avg_sentiment))
                
                trending_stocks.append({
                    'ticker': ticker,
                    'mentions': stats['mentions'],
                    'average_sentiment': round(avg_sentiment, 3),
                    'positive_mentions': stats['positive_count'],
                    'negative_mentions': stats['negative_count'],
                    'trending_score': round(trending_score, 2)
                })
        
        # Sort by trending score
        trending_stocks.sort(key=lambda x: x['trending_score'], reverse=True)
        
        return jsonify({
            'success': True,
            'trending_stocks': trending_stocks[:20],  # Top 20
            'time_range_hours': hours
        })
        
    except Exception as e:
        logger.error(f"Error getting trending stocks: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@news_bp.route('/stock/<ticker>', methods=['GET'])
def get_stock_info(ticker):
    """Get comprehensive stock information including current data and recent mentions."""
    try:
        # Get current stock data
        stock_data = scanner.get_stock_data(ticker.upper())
        
        # Get recent mentions
        hours = int(request.args.get('hours', 24))
        since = datetime.utcnow() - timedelta(hours=hours)
        
        recent_posts = SocialPost.query.filter(
            SocialPost.mentioned_tickers.contains(f'"{ticker.upper()}"'),
            SocialPost.scraped_at >= since
        ).order_by(SocialPost.scraped_at.desc()).limit(10).all()
        
        # Calculate sentiment summary
        sentiment_scores = [post.sentiment_score for post in recent_posts if post.sentiment_score is not None]
        avg_sentiment = sum(sentiment_scores) / len(sentiment_scores) if sentiment_scores else 0
        
        return jsonify({
            'success': True,
            'ticker': ticker.upper(),
            'stock_data': stock_data,
            'sentiment_summary': {
                'average_sentiment': round(avg_sentiment, 3),
                'total_mentions': len(recent_posts),
                'time_range_hours': hours
            },
            'recent_mentions': [post.to_dict() for post in recent_posts]
        })
        
    except Exception as e:
        logger.error(f"Error getting stock info for {ticker}: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@news_bp.route('/alerts', methods=['GET'])
def get_alerts():
    """Get active alerts."""
    try:
        active_alerts = Alert.query.filter_by(is_active=True).order_by(Alert.triggered_at.desc()).all()
        
        return jsonify({
            'success': True,
            'alerts': [alert.to_dict() for alert in active_alerts]
        })
        
    except Exception as e:
        logger.error(f"Error getting alerts: {str(e)}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

