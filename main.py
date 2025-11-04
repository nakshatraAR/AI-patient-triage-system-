from flask import Flask, render_template, request, redirect, url_for, session
from datetime import datetime
import os

# Optional: CNN model
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image
import numpy as np

# Optional: OpenCV fallback
import cv2

app = Flask(__name__)
app.secret_key = 'your-secret-key'

UPLOAD_FOLDER = 'static/uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Load your trained CNN model
model = load_model('xray_model.h5')  # Must be in your root directory
class_names = ['chest', 'hand', 'skull']

# Store patients
patient_queue = []

# ----------------------------
# CNN + OpenCV fallback logic
# ----------------------------
def predict_body_part(img_path):
    try:
        img = image.load_img(img_path, target_size=(224, 224))
        img_array = image.img_to_array(img)
        img_array = np.expand_dims(img_array, axis=0)
        img_array = img_array / 255.0
        prediction = model.predict(img_array)
        predicted_index = np.argmax(prediction[0])
        return class_names[predicted_index]
    except:
        return detect_body_part_opencv(img_path)

def detect_body_part_opencv(image_path):
    img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
    img = cv2.resize(img, (500, 500))
    edges = cv2.Canny(img, 50, 150)
    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    if len(contours) < 50:
        return "skull"
    elif any(cv2.contourArea(cnt) > 10000 for cnt in contours):
        return "chest"
    elif any(cv2.arcLength(cnt, True) > 1000 for cnt in contours):
        return "hand"
    else:
        return "unknown"

# ----------------------------
# Routes
# ----------------------------

@app.route('/')
def home():
    return render_template('login.html')

@app.route('/loginform', methods=['GET', 'POST'])
def loginform():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user_type = request.form['user']
        doctor_name = request.form.get('visit_doctor_name', '').strip()

        if user_type == 'doctor':
            session['doctor_name'] = doctor_name  # ✅ Save to session
            return redirect('/dashboard')
        elif user_type == 'patient':
            return redirect('/upload')
    return render_template('loginform.html')

@app.route('/upload', methods=['GET', 'POST'])
def upload():
    if request.method == 'POST':
        file = request.files['file']
        filename = file.filename
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)

        predicted_part = predict_body_part(filepath)

        if predicted_part == "chest":
            priority = "High"
        elif predicted_part == "skull":
            priority = "Medium"
        elif predicted_part == "hand":
            priority = "Low"
        else:
            priority = "Low"

        patient = {
            'patient_name': request.form['patient_name'],
            'age': request.form['age'],
            'gender': request.form['gender'],
            'hospital': request.form['hospital'],
            'visitor': request.form['visitor'],
            'ref_doctor': request.form['ref_doctor'],
            'visit_doctor': request.form['visit_doctor'],
            'injury_type': request.form['injury_type'],
            'injury_date': request.form['injury_date'],
            'image': filename,
            'part': predicted_part,
            'priority': priority,
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }

        patient_queue.append(patient)
        session['latest_patient'] = patient
        return redirect('/result')
    return render_template('upload.html')

@app.route('/result')
def result():
    patient = session.get('latest_patient')
    return render_template('result.html', patient=patient)

@app.route('/dashboard')
def dashboard():
    doctor_name = session.get('doctor_name', 'Doctor')

    # Sort by Priority
    priority_order = {'High': 0, 'Medium': 1, 'Low': 2}
    sorted_patients = sorted(patient_queue, key=lambda x: priority_order.get(x['priority'], 3))

    # Mark today's cases
    today = datetime.now().strftime('%Y-%m-%d')
    for p in sorted_patients:
        p['is_today'] = p['timestamp'].startswith(today)

    return render_template(
        'doctor_dashboard.html',
        doctor_name=doctor_name,
        patients=sorted_patients,
        total=len(sorted_patients)
    )

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')
