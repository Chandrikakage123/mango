# 🥭 MangoScan — Mango Leaf Disease Detection

An AI-powered web application that detects mango leaf diseases from uploaded images, built with Flask, SQLite, and Python.

## 🌿 Features
- **6 Disease Detection**: Anthracnose, Bacterial Canker, Powdery Mildew, Die Back, Sooty Mould, Healthy
- **Image Analysis**: Color-feature-based detection using PIL and NumPy
- **SQLite Database**: Stores all scans with metadata (confidence, severity, timestamps)
- **Detection History**: Browse and delete past scans with pagination
- **Analytics Dashboard**: Charts showing disease distribution, confidence stats
- **REST API**: JSON endpoints for integrations
- **Responsive Design**: Works on mobile and desktop

## 🛠️ Tech Stack
| Layer | Technology |
|-------|-----------|
| Backend | Python 3.11, Flask 3.x |
| Database | SQLite (via Python `sqlite3`) |
| Image Processing | Pillow, NumPy |
| Frontend | HTML5, CSS3, Vanilla JS |
| Deployment | Render (free tier) / Railway |

## 🚀 Local Setup

```bash
# 1. Clone / navigate to folder
cd mango_disease

# 2. Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the app
python app.py
# Open: http://localhost:5000
```

## 📁 Project Structure
```
mango_disease/
├── app.py              # Main Flask app + disease detection engine
├── wsgi.py             # WSGI entry for production
├── requirements.txt    # Python dependencies
├── Procfile            # Render/Heroku process definition
├── render.yaml         # Render deployment config
├── mango_disease.db    # SQLite database (auto-created)
├── templates/
│   ├── index.html      # Home / upload page
│   ├── history.html    # Scan history
│   └── stats.html      # Analytics dashboard
└── static/
    ├── css/style.css   # All styles
    ├── js/main.js      # Frontend logic
    └── uploads/        # Uploaded images (auto-created)
```

## 🌐 Deployment on Render (Free)

1. **Push to GitHub**
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git remote add origin https://github.com/YOUR_USERNAME/mangoscan.git
   git push -u origin main
   ```

2. **Deploy on Render**
   - Go to [render.com](https://render.com) → Sign up free
   - Click **New** → **Web Service**
   - Connect your GitHub repo
   - Settings:
     - **Build Command**: `pip install -r requirements.txt`
     - **Start Command**: `gunicorn wsgi:app`
     - **Environment**: Python 3
   - Click **Create Web Service**
   - Your live URL: `https://mangoscan.onrender.com`

3. **Deploy on Railway (Alternative)**
   - Go to [railway.app](https://railway.app)
   - New Project → Deploy from GitHub Repo
   - Add variable: `PORT=5000`
   - Deploys automatically!

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Home page |
| POST | `/detect` | Upload image → get disease result |
| GET | `/history` | Scan history page |
| GET | `/stats` | Analytics page |
| GET | `/api/detections` | Last 20 detections (JSON) |
| GET | `/api/stats` | Disease count stats (JSON) |
| POST | `/delete/<id>` | Delete a detection |

### POST /detect Response Example
```json
{
  "success": true,
  "disease": "Anthracnose",
  "confidence": 0.87,
  "confidence_pct": 87.0,
  "severity": "High",
  "description": "Fungal disease caused by Colletotrichum gloeosporioides...",
  "treatment": "Copper oxychloride 50% WP @ 3g/L water",
  "recommendations": ["Apply copper-based fungicides...", "..."],
  "image_url": "/static/uploads/filename.jpg"
}
```

## 🗄️ Database Schema

```sql
-- Detections table
CREATE TABLE detections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    original_name TEXT,
    disease TEXT NOT NULL,
    confidence REAL NOT NULL,
    severity TEXT NOT NULL,
    recommendations TEXT NOT NULL,
    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
    image_width INTEGER,
    image_height INTEGER,
    file_size INTEGER
);

-- Stats table
CREATE TABLE disease_stats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    disease TEXT UNIQUE NOT NULL,
    count INTEGER DEFAULT 0,
    last_detected DATETIME
);
```

## 📊 Diseases Detected

| Disease | Type | Key Symptoms |
|---------|------|-------------|
| Anthracnose | Fungal | Dark sunken lesions |
| Bacterial Canker | Bacterial | Water-soaked spots with yellow halo |
| Powdery Mildew | Fungal | White powdery coating |
| Die Back | Fungal | Progressive twig death |
| Sooty Mould | Secondary | Black coating from insect secretions |
| Healthy | — | No disease detected |

## 📄 License
MIT License — free for educational and commercial use.
