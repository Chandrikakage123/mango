"""
MangoScan - Disease Detection Engine (cv2-FREE)
Uses: Pillow + NumPy + scikit-learn only - works on Render guaranteed
"""
import os, pickle, warnings
import numpy as np
from PIL import Image
warnings.filterwarnings('ignore')

MODEL_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'models', 'disease_model.pkl')

DISEASES = {
    "Anthracnose": {
        "description": "Fungal disease (Colletotrichum gloeosporioides) causing dark sunken necrotic lesions on leaves and fruits.",
        "recommendations": ["Apply copper-based fungicides (Copper oxychloride 50% WP @ 3g/L) every 2 weeks","Remove and destroy all infected plant material immediately","Improve air circulation by pruning overcrowded branches","Avoid overhead irrigation — use drip irrigation","Apply preventive fungicide before rainy season"],
        "treatment": "Copper oxychloride 50% WP @ 3g/L or Mancozeb 75% WP @ 2.5g/L","color": "#92400e"},
    "Bacterial Canker": {
        "description": "Bacterial infection (Xanthomonas campestris) producing water-soaked lesions with yellow halos that turn brown and crack.",
        "recommendations": ["Spray Bordeaux mixture (1%) or copper hydroxide on affected areas","Prune and burn infected branches — disinfect tools with 10% bleach","Apply streptocycline sulfate 200 ppm as protective spray","Avoid mechanical injuries to bark","Improve drainage to reduce moisture"],
        "treatment": "Streptocycline 200ppm + Copper oxychloride 0.3% every 10 days","color": "#eab308"},
    "Powdery Mildew": {
        "description": "Fungal disease (Oidium mangiferae) producing white powdery coating on young leaves and flowers.",
        "recommendations": ["Apply wettable sulfur 0.2% at 15-day intervals during flowering","Use Hexaconazole 5% EC @ 1ml/L or Propiconazole 0.1%","Spray in early morning or evening to avoid phytotoxicity","Maintain proper tree spacing to reduce humidity","Remove infected panicles and fallen leaves promptly"],
        "treatment": "Wettable Sulfur 80% WP @ 2g/L or Hexaconazole 5% EC @ 1ml/L","color": "#94a3b8"},
    "Die Back": {
        "description": "Fungal disease (Lasiodiplodia theobromae) causing progressive death of branches from tips downward.",
        "recommendations": ["Prune affected branches 15cm below infection point","Seal pruning wounds with Bordeaux paste or Carbendazim 0.1%","Spray copper oxychloride 0.3% on entire canopy","Apply potassium and phosphorus fertilizers for tree health","Avoid bark injuries which serve as entry points"],
        "treatment": "Carbendazim 50% WP @ 1g/L + Copper oxychloride 0.3%","color": "#ef4444"},
    "Sooty Mould": {
        "description": "Black fungal coating (Capnodium sp.) from honeydew secreted by mealybugs, aphids, and scale insects.",
        "recommendations": ["Control insects first: spray Imidacloprid 0.05% or Thiamethoxam","Apply starch solution (1%) to leaves and peel off dried mould","Use fish oil resin soap solution to remove honeydew","Prune overcrowded branches to reduce insect sites","Introduce natural predators like ladybugs"],
        "treatment": "Imidacloprid 17.8% SL @ 0.5ml/L for insects + starch wash","color": "#374151"},
    "Healthy": {
        "description": "No disease detected. Leaf shows healthy green coloration with no visible lesions or abnormalities.",
        "recommendations": ["Continue regular balanced fertilization (N:P:K = 10:10:10)","Maintain proper irrigation — avoid waterlogging and drought","Apply preventive copper-based spray before monsoon","Monitor weekly for early pest or disease signs","Ensure adequate spacing for airflow and sunlight"],
        "treatment": "No treatment required — maintain good agronomic practices","color": "#22c55e"},
}
DISEASE_LABELS = list(DISEASES.keys())

# ── Feature Extraction (Pillow + NumPy only) ──────────────────────────────────

def rgb_to_hsv(arr):
    r,g,b = arr[:,:,0]/255.0, arr[:,:,1]/255.0, arr[:,:,2]/255.0
    maxc = np.maximum(np.maximum(r,g),b)
    minc = np.minimum(np.minimum(r,g),b)
    v = maxc
    diff = maxc - minc + 1e-10
    s = np.where(maxc>0, diff/maxc, 0.0)
    h = np.zeros_like(r)
    mr=(maxc==r)&(diff>1e-9); mg=(maxc==g)&(diff>1e-9); mb=(maxc==b)&(diff>1e-9)
    h[mr] = ((g[mr]-b[mr])/diff[mr]) % 6
    h[mg] = (b[mg]-r[mg])/diff[mg] + 2
    h[mb] = (r[mb]-g[mb])/diff[mb] + 4
    return np.stack([h/6.0, s, v], axis=2)

def extract_hsv_histogram(arr, bins=32):
    hsv = rgb_to_hsv(arr)
    feats = []
    for ch,b in enumerate([bins, bins//2, bins//2]):
        hist,_ = np.histogram(hsv[:,:,ch].flatten(), bins=b, range=(0,1))
        hist = hist.astype(np.float32); feats.extend((hist/(hist.sum()+1e-10)).tolist())
    return np.array(feats)  # 64

def extract_color_moments(arr):
    feats = []
    for ch in range(3):
        c = arr[:,:,ch]/255.0; m=float(np.mean(c)); sd=float(np.std(c))
        sk=float(np.mean(((c-m)/(sd+1e-6))**3))
        feats.extend([m, sd, np.clip(sk/10.0,-1,1)])
    return np.array(feats)  # 9

def extract_lbp_texture(arr):
    gray = (0.299*arr[:,:,0]+0.587*arr[:,:,1]+0.114*arr[:,:,2])/255.0
    feats = []
    for dy,dx in [(-1,-1),(-1,0),(-1,1),(0,-1),(0,1),(1,-1),(1,0),(1,1)]:
        shifted = np.roll(np.roll(gray,dy,axis=0),dx,axis=1)
        diff = gray - shifted
        hist,_ = np.histogram(diff.flatten(), bins=16, range=(-1,1))
        hist=hist.astype(np.float32); feats.extend((hist/(hist.sum()+1e-10)).tolist())
    return np.array(feats)  # 128

def extract_lesion_features(arr):
    r,g,b = arr[:,:,0]/255.0, arr[:,:,1]/255.0, arr[:,:,2]/255.0
    hsv = rgb_to_hsv(arr); h,s,v = hsv[:,:,0],hsv[:,:,1],hsv[:,:,2]
    total = arr.shape[0]*arr.shape[1]
    dark_ratio   = float(((v<0.25)&(s>0.10)).sum())/total
    brown_ratio  = float(((h>=0.02)&(h<=0.10)&(s>0.35)&(v>0.20)&(v<0.75)).sum())/total
    yellow_ratio = float(((h>=0.08)&(h<=0.18)&(s>0.45)&(v>0.50)).sum())/total
    white_ratio  = float(((s<0.20)&(v>0.80)).sum())/total
    black_ratio  = float((v<0.18).sum())/total
    green_ratio  = float(((h>=0.20)&(h<=0.45)&(s>0.25)&(v>0.25)).sum())/total
    gray = 0.299*r+0.587*g+0.114*b
    variance = float(np.var(gray))
    hist,_ = np.histogram(gray.flatten(),bins=64,range=(0,1))
    hn = hist.astype(np.float32)/(hist.sum()+1e-10)
    entropy = float(-np.sum(hn*np.log2(hn+1e-10)))/6.0
    rg_ratio = float(np.mean(r)/(np.mean(g)+1e-10))/3.0
    return np.array([dark_ratio,brown_ratio,yellow_ratio,white_ratio,
                     black_ratio,green_ratio,variance,entropy,rg_ratio,
                     float(np.mean(s)),float(np.std(s))])  # 11

def extract_all_features(image_path):
    img = Image.open(image_path).convert('RGB').resize((128,128), Image.LANCZOS)
    arr = np.array(img, dtype=np.float32)
    f = np.concatenate([extract_hsv_histogram(arr), extract_color_moments(arr),
                        extract_lbp_texture(arr), extract_lesion_features(arr)])
    return np.clip(f, -2, 2)  # 212 features total

# ── Synthetic Image Generation ────────────────────────────────────────────────

def make_leaf_image(disease):
    rng = np.random
    arr = np.zeros((200,200,3), dtype=np.uint8)
    arr[:,:,0]=rng.randint(35,85,(200,200)); arr[:,:,1]=rng.randint(90,160,(200,200)); arr[:,:,2]=rng.randint(25,75,(200,200))
    if disease=='Healthy':
        arr[:,:,0]=rng.randint(40,90,(200,200)); arr[:,:,1]=rng.randint(120,185,(200,200)); arr[:,:,2]=rng.randint(30,80,(200,200))
    elif disease=='Anthracnose':
        from PIL import ImageDraw
        img_pil = Image.fromarray(arr)
        draw = ImageDraw.Draw(img_pil)
        for _ in range(rng.randint(6,18)):
            cx,cy,rad = int(rng.randint(10,190)),int(rng.randint(10,190)),int(rng.randint(6,24))
            col=(int(rng.randint(60,130)),int(rng.randint(20,70)),int(rng.randint(10,45)))
            draw.ellipse([cx-rad,cy-rad,cx+rad,cy+rad],fill=col)
        arr = np.array(img_pil)
    elif disease=='Bacterial Canker':
        from PIL import ImageDraw
        img_pil = Image.fromarray(arr); draw = ImageDraw.Draw(img_pil)
        for _ in range(rng.randint(4,14)):
            cx,cy=int(rng.randint(15,185)),int(rng.randint(15,185))
            ro=int(rng.randint(10,25)); ri=max(4,ro-int(rng.randint(4,10)))
            draw.ellipse([cx-ro,cy-ro,cx+ro,cy+ro],fill=(int(rng.randint(160,230)),int(rng.randint(160,220)),int(rng.randint(20,60))))
            draw.ellipse([cx-ri,cy-ri,cx+ri,cy+ri],fill=(int(rng.randint(90,150)),int(rng.randint(60,110)),int(rng.randint(20,55))))
        arr = np.array(img_pil)
    elif disease=='Powdery Mildew':
        for _ in range(rng.randint(2,6)):
            x1,y1=int(rng.randint(0,100)),int(rng.randint(0,100))
            x2,y2=min(x1+int(rng.randint(40,120)),200),min(y1+int(rng.randint(40,120)),200)
            arr[y1:y2,x1:x2,0]=rng.randint(210,248,(y2-y1,x2-x1))
            arr[y1:y2,x1:x2,1]=rng.randint(215,250,(y2-y1,x2-x1))
            arr[y1:y2,x1:x2,2]=rng.randint(210,248,(y2-y1,x2-x1))
    elif disease=='Die Back':
        bh=int(rng.randint(40,145))
        arr[:bh,:,0]=rng.randint(80,165,(bh,200)); arr[:bh,:,1]=rng.randint(25,100,(bh,200)); arr[:bh,:,2]=rng.randint(10,52,(bh,200))
    elif disease=='Sooty Mould':
        arr=(arr*0.35).astype(np.uint8)
        for _ in range(rng.randint(2,6)):
            x1,y1=int(rng.randint(0,150)),int(rng.randint(0,150))
            h2,w2=int(rng.randint(25,70)),int(rng.randint(25,70))
            y2,x2=min(y1+h2,200),min(x1+w2,200)
            arr[y1:y2,x1:x2]=rng.randint(3,35,(y2-y1,x2-x1,3))
    return arr

# ── Train & Load Model ────────────────────────────────────────────────────────

def train_model():
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.preprocessing import StandardScaler, LabelEncoder
    import tempfile
    print("🌿 Training model (Pillow+NumPy only, no cv2)...")
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    tmpdir = tempfile.mkdtemp()
    X, y = [], []
    for disease in DISEASE_LABELS:
        count = 0
        for _ in range(500):
            if count >= 250: break
            try:
                arr = make_leaf_image(disease)
                p = os.path.join(tmpdir, f'{count}.jpg')
                Image.fromarray(arr.astype(np.uint8)).save(p, 'JPEG', quality=90)
                f = extract_all_features(p)
                if not np.any(np.isnan(f)): X.append(f); y.append(disease); count+=1
            except: pass
        print(f"  ✓ {disease}: {count}")
    X,y = np.array(X),np.array(y)
    print(f"📊 {X.shape[0]} samples × {X.shape[1]} features")
    le = LabelEncoder(); y_enc = le.fit_transform(y)
    scaler = StandardScaler(); X_sc = scaler.fit_transform(X)
    rf = RandomForestClassifier(n_estimators=200, max_depth=None, min_samples_split=2,
                                 class_weight='balanced', random_state=42, n_jobs=-1)
    rf.fit(X_sc, y_enc)
    with open(MODEL_PATH,'wb') as f: pickle.dump({'model':rf,'scaler':scaler,'le':le,'v':2},f)
    print(f"✅ Model saved!")
    return rf, scaler, le

def load_model():
    if not os.path.exists(MODEL_PATH): return train_model()
    try:
        with open(MODEL_PATH,'rb') as f: data=pickle.load(f)
        return data['model'],data['scaler'],data['le']
    except: return train_model()

_model_cache = None
def get_model():
    global _model_cache
    if _model_cache is None: _model_cache = load_model()
    return _model_cache

def predict_disease(image_path):
    model,scaler,le = get_model()
    features = extract_all_features(image_path)
    proba = model.predict_proba(scaler.transform([features]))[0]
    idx = int(np.argmax(proba))
    label = le.inverse_transform([idx])[0]
    conf = float(proba[idx])
    all_probs = {le.inverse_transform([i])[0]: round(float(p)*100,1) for i,p in enumerate(proba)}
    if label=="Healthy": sev="None"
    elif conf>=0.85: sev="Critical"
    elif conf>=0.70: sev="High"
    elif conf>=0.55: sev="Moderate"
    else: sev="Low"
    info = DISEASES[label]
    return {"disease":label,"confidence":round(conf,4),"confidence_pct":round(conf*100,1),
            "severity":sev,"description":info["description"],"recommendations":info["recommendations"],
            "treatment":info["treatment"],"all_diseases":dict(sorted(all_probs.items(),key=lambda x:-x[1]))}

if __name__=='__main__': train_model()
