# Stock Screener - Indonesian Stocks

A full-stack stock analysis application for Indonesian stocks (IDX) with AI-powered insights.

## Features

- **Stock Scanner**: Multiple screening strategies (Uptrend, Value, Dividend, Momentum, Breakout, BSJP, BPJS, etc.)
- **Technical Analysis**: RSI, MACD, Moving Averages, Trend Score, Overall Score
- **AI Assistant**: Chat with AI about stocks, get analysis and recommendations
- **Watchlist**: Track your favorite stocks
- **Top Movers**: View top gainers and losers
- **Stock Detail**: Detailed view with charts and technical indicators

## Tech Stack

### Backend
- Python 3.11+
- FastAPI
- Yahoo Finance API
- Pandas, NumPy

### Frontend
- Vue.js 3
- Vite
- Chart.js
- Axios

## Installation

### Prerequisites
- Python 3.11 or higher
- Node.js 18 or higher
- npm or yarn

### Backend Setup

```bash
# Navigate to backend directory
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Run the server
python main.py
```

The API will be available at `http://localhost:8000`

### Frontend Setup

```bash
# Navigate to frontend directory
cd frontend

# Install dependencies
npm install

# Run development server
npm run dev
```

The app will be available at `http://localhost:3000`

## Configuration

### AI Settings

1. Get an API key from [OpenRouter](https://openrouter.ai/keys)
2. Open the app and go to Settings
3. Enter your API key
4. Choose your preferred model and language

### Available AI Models
- **Gemma 2 (Fast)**: Free, fast responses
- **Llama 3.1 (Balanced)**: Good balance of speed and quality
- **GPT-4o Mini (Quality)**: Higher quality analysis
- **Claude 3.5 (Best)**: Best quality, slower

## Usage

### Quick Scan
1. Go to Dashboard
2. Click on any screener type
3. View results with matching criteria

### Stock Detail
1. Click on any ticker symbol
2. View price chart, technical analysis
3. Get AI analysis

### AI Assistant
1. Go to AI Assistant page
2. Ask questions about stocks
3. Get real-time data and AI insights

### Watchlist
1. Add stocks to your watchlist
2. Track prices and changes
3. Run AI analysis on your watchlist

## API Endpoints

### Stocks
- `GET /api/tickers` - Get all tickers
- `GET /api/stock/{ticker}` - Get stock info
- `GET /api/stock/{ticker}/analysis` - Get technical analysis
- `GET /api/stock/{ticker}/chart` - Get chart data

### Scanner
- `GET /api/screener-types` - Get available screener types
- `POST /api/scan` - Run stock scan

### Watchlist
- `GET /api/watchlist` - Get watchlist
- `POST /api/watchlist/add` - Add to watchlist
- `DELETE /api/watchlist/{ticker}` - Remove from watchlist

### AI
- `POST /api/ai/analyze` - Get AI analysis
- `POST /api/ai/chat` - Chat with AI

### Settings
- `GET /api/settings` - Get settings
- `POST /api/settings` - Update settings

## Project Structure

```
stock-screener/
├── backend/
│   ├── main.py              # FastAPI server
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/      # Vue components
│   │   ├── views/           # Page views
│   │   ├── router/          # Vue Router
│   │   ├── App.vue
│   │   ├── main.js
│   │   └── style.css
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── data/
│   └── data_provider.py     # Data fetching
├── indicators/
│   └── technical.py         # Technical analysis
├── screens/
│   ├── ai_analysis.py       # AI integration
│   ├── watchlist.py
│   └── ...
├── main.py                  # CLI entry point
└── README.md
```

## CLI Usage

The original CLI version is still available:

```bash
python main.py
```

## Development

### Running in Development Mode

```bash
# Terminal 1 - Backend
cd backend
python main.py

# Terminal 2 - Frontend
cd frontend
npm run dev
```

### Building for Production

```bash
# Frontend
cd frontend
npm run build
```

## License

MIT License

## Acknowledgments

- Yahoo Finance API for stock data
- OpenRouter for AI capabilities
- IDX (Indonesia Stock Exchange)
