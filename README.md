# Stock News Scanner

A real-time stock market sentiment analysis platform that automatically scans social media (Reddit) for news and discussions that may influence stock movements. The system runs automated scans every 10 minutes during US market hours (9:30 AM - 4:00 PM ET, Monday-Friday).

## Features

### 🔍 **Automated News Scanning**
- Scans multiple financial subreddits (r/stocks, r/investing, r/SecurityAnalysis, etc.)
- Runs every 10 minutes during market hours
- Intelligent filtering for stock-relevant content

### 📊 **Sentiment Analysis**
- Advanced sentiment analysis using TextBlob and financial indicators
- Custom scoring system for financial context
- Real-time sentiment tracking for individual stocks

### 📈 **Trending Stocks Dashboard**
- Real-time trending stocks based on mention frequency and sentiment
- Interactive charts and visualizations
- Stock-specific sentiment summaries

### ⏰ **Market Hours Automation**
- Automatic detection of US market hours
- Timezone-aware scheduling (Eastern Time)
- Holiday-aware trading day detection

### 🎨 **Modern Web Interface**
- Beautiful dark gradient UI design
- Responsive design for desktop and mobile
- Real-time data updates
- Interactive search and filtering

## Technology Stack

### Backend
- **Flask** - Web framework
- **SQLAlchemy** - Database ORM
- **APScheduler** - Task scheduling
- **TextBlob** - Sentiment analysis
- **Manus API Hub** - Reddit data access

### Frontend
- **React** - UI framework
- **Tailwind CSS** - Styling
- **Shadcn/UI** - Component library
- **Lucide Icons** - Icon system
- **Recharts** - Data visualization

### Database
- **SQLite** - Development database
- **PostgreSQL** - Production ready

## Installation

### Prerequisites
- Python 3.11+
- Node.js 20+
- Git

### Backend Setup

1. Clone the repository:
```bash
git clone <repository-url>
cd stock-news-scanner
```

2. Create and activate virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install Python dependencies:
```bash
pip install -r requirements.txt
```

4. Download NLTK data:
```bash
python -c "import nltk; nltk.download('punkt'); nltk.download('brown')"
```

5. Start the Flask server:
```bash
python src/main.py
```

### Frontend Setup

1. Navigate to frontend directory:
```bash
cd stock-news-frontend
```

2. Install dependencies:
```bash
pnpm install
```

3. Start development server:
```bash
pnpm run dev
```

4. Build for production:
```bash
pnpm run build
```

## API Endpoints

### News Scanning
- `POST /api/news/scan/reddit` - Trigger manual Reddit scan
- `GET /api/news/scan/status` - Get scan status and logs

### Data Retrieval
- `GET /api/news/posts` - Get social media posts with filtering
- `GET /api/news/sentiment/{ticker}` - Get sentiment for specific stock
- `GET /api/news/trending` - Get trending stocks
- `GET /api/news/stock/{ticker}` - Get comprehensive stock info

### Scheduler
- `GET /api/scheduler/status` - Get scheduler status
- `POST /api/scheduler/start` - Start scheduler
- `POST /api/scheduler/stop` - Stop scheduler

## Database Schema

### Core Tables
- **news_articles** - News article storage
- **social_posts** - Social media posts
- **stock_mentions** - Stock ticker mentions
- **stock_data** - Current stock information
- **alerts** - System alerts
- **scan_logs** - Scanning operation logs

## Configuration

### Market Hours
- **Trading Hours**: 9:30 AM - 4:00 PM ET
- **Trading Days**: Monday - Friday
- **Scan Frequency**: Every 10 minutes during market hours

### Sentiment Analysis
- **Positive Indicators**: "beat expectations", "strong growth", "breakthrough"
- **Negative Indicators**: "miss", "decline", "lawsuit", "investigation"
- **Score Range**: -1.0 (very negative) to +1.0 (very positive)

### Source Credibility Weights
- **Tier 1 (1.0)**: Reuters, Bloomberg, WSJ, Financial Times
- **Tier 2 (0.8)**: CNBC, MarketWatch, Yahoo Finance
- **Tier 3 (0.6)**: Reddit financial subreddits
- **Tier 4 (0.4)**: General sources

## Deployment

### Production Deployment

1. Update requirements:
```bash
pip freeze > requirements.txt
```

2. Build frontend:
```bash
cd stock-news-frontend
pnpm run build
cp -r dist/* ../src/static/
```

3. Deploy using Manus services:
```bash
# Deploy backend (includes frontend)
manus deploy backend --framework flask --project-dir .
```

### Environment Variables
- `FLASK_ENV=production`
- `DATABASE_URL` - Production database URL
- `SECRET_KEY` - Flask secret key

## Usage

### Manual Scanning
1. Open the web interface
2. Click "Scan Reddit" to trigger manual scan
3. View results in "Trending Stocks" and "Recent Posts" tabs

### Automated Operation
- The system automatically starts scanning when deployed
- Scans run every 10 minutes during market hours
- View scheduler status in the "Analytics" tab

### Stock Search
1. Enter a stock ticker (e.g., AAPL) in the search box
2. Click the search button
3. View detailed sentiment analysis and recent mentions

## Monitoring

### System Health
- Check `/api/scheduler/status` for scheduler health
- Monitor scan logs in the Analytics dashboard
- Review error rates and execution times

### Data Quality
- Sentiment score distribution
- Mention frequency trends
- Source credibility metrics

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Disclaimer

This tool is for educational and research purposes only. It should not be used as the sole basis for investment decisions. Always conduct your own research and consult with financial advisors before making investment choices.

## Support

For issues and questions:
1. Check the GitHub Issues page
2. Review the API documentation
3. Contact the development team

---

**Built with ❤️ for the trading community**

