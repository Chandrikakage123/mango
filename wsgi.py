import os

# Pre-load model on startup (trains automatically if not found)
MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'models', 'disease_model.pkl')
if not os.path.exists(MODEL_PATH):
    print("🌿 No model found — training now (takes ~30 seconds)...")
    try:
        from detector import train_model
        train_model()
    except Exception as e:
        print(f"⚠️ Training error: {e}")

from app import app, init_db

with app.app_context():
    init_db()

if __name__ == "__main__":
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)


