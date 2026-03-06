import os
import sqlite3
import json
from datetime import datetime
from flask import Flask, render_template, request, jsonify, redirect, url_for, g, send_from_directory
from werkzeug.utils import secure_filename
from detector import predict_disease, DISEASES

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'mango-disease-detector-2024')

# Render-safe paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join('/tmp', 'mango_uploads')
DB_PATH = os.path.join(BASE_DIR, 'mango_disease.db')

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
app.config['DATABASE'] = DB_PATH
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# ─── Database ─────────────────────────────────────────────────────────────────

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(app.config['DATABASE'])
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(error):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        db.executescript('''
            CREATE TABLE IF NOT EXISTS detections (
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
            CREATE TABLE IF NOT EXISTS disease_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                disease TEXT UNIQUE NOT NULL,
                count INTEGER DEFAULT 0,
                last_detected DATETIME
            );
        ''')
        db.commit()

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    db = get_db()
    recent = db.execute(
        'SELECT * FROM detections ORDER BY timestamp DESC LIMIT 6'
    ).fetchall()
    stats = db.execute('SELECT COUNT(*) as total FROM detections').fetchone()
    disease_counts = db.execute(
        'SELECT disease, COUNT(*) as cnt FROM detections GROUP BY disease ORDER BY cnt DESC'
    ).fetchall()
    return render_template('index.html', recent=recent, stats=stats, disease_counts=disease_counts)

@app.route('/detect', methods=['POST'])
def detect():
    if 'image' not in request.files:
        return jsonify({'error': 'No image uploaded'}), 400
    
    file = request.files['image']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Use PNG, JPG, JPEG, GIF, or WEBP'}), 400
    
    filename = secure_filename(file.filename)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_')
    filename = timestamp + filename
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    file.save(filepath)
    
    # Get image metadata
    try:
        img = Image.open(filepath)
        width, height = img.size
        file_size = os.path.getsize(filepath)
    except:
        width, height, file_size = 0, 0, 0
    
    result = predict_disease(filepath)
    recommendations_json = json.dumps(result['recommendations'])
    
    db = get_db()
    cursor = db.execute(
        '''INSERT INTO detections 
           (filename, original_name, disease, confidence, severity, recommendations, image_width, image_height, file_size)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (filename, file.filename, result['disease'], result['confidence'],
         result['severity'], recommendations_json, width, height, file_size)
    )
    detection_id = cursor.lastrowid
    
    # Update stats
    db.execute(
        '''INSERT INTO disease_stats (disease, count, last_detected) VALUES (?, 1, CURRENT_TIMESTAMP)
           ON CONFLICT(disease) DO UPDATE SET count=count+1, last_detected=CURRENT_TIMESTAMP''',
        (result['disease'],)
    )
    db.commit()
    
    return jsonify({
        'success': True,
        'id': detection_id,
        'filename': filename,
        'image_url': f'/uploads/{filename}',
        **result
    })

@app.route('/history')
def history():
    db = get_db()
    page = request.args.get('page', 1, type=int)
    per_page = 12
    offset = (page - 1) * per_page
    
    detections = db.execute(
        'SELECT * FROM detections ORDER BY timestamp DESC LIMIT ? OFFSET ?',
        (per_page, offset)
    ).fetchall()
    
    total = db.execute('SELECT COUNT(*) as cnt FROM detections').fetchone()['cnt']
    total_pages = (total + per_page - 1) // per_page
    
    return render_template('history.html', 
                         detections=detections, 
                         page=page, 
                         total_pages=total_pages,
                         total=total)

@app.route('/stats')
def stats():
    db = get_db()
    disease_data = db.execute(
        'SELECT disease, COUNT(*) as cnt, AVG(confidence) as avg_conf FROM detections GROUP BY disease'
    ).fetchall()
    monthly = db.execute(
        '''SELECT strftime('%Y-%m', timestamp) as month, COUNT(*) as cnt 
           FROM detections GROUP BY month ORDER BY month DESC LIMIT 6'''
    ).fetchall()
    total = db.execute('SELECT COUNT(*) as cnt FROM detections').fetchone()['cnt']
    avg_conf = db.execute('SELECT AVG(confidence) as avg FROM detections').fetchone()['avg']
    
    return render_template('stats.html', 
                         disease_data=disease_data,
                         monthly=monthly, 
                         total=total,
                         avg_conf=round(avg_conf * 100, 1) if avg_conf else 0)

@app.route('/api/detections')
def api_detections():
    db = get_db()
    detections = db.execute(
        'SELECT * FROM detections ORDER BY timestamp DESC LIMIT 20'
    ).fetchall()
    return jsonify([dict(d) for d in detections])

@app.route('/api/stats')
def api_stats():
    db = get_db()
    data = db.execute(
        'SELECT disease, COUNT(*) as count FROM detections GROUP BY disease'
    ).fetchall()
    return jsonify([dict(d) for d in data])

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/delete/<int:id>', methods=['POST'])
def delete_detection(id):
    db = get_db()
    detection = db.execute('SELECT filename FROM detections WHERE id=?', (id,)).fetchone()
    if detection:
        filepath = os.path.join(UPLOAD_FOLDER, detection['filename'])
        if os.path.exists(filepath):
            os.remove(filepath)
        db.execute('DELETE FROM detections WHERE id=?', (id,))
        db.commit()
    return redirect(url_for('history'))

if __name__ == '__main__':
    init_db()
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=False, host='0.0.0.0', port=port)
