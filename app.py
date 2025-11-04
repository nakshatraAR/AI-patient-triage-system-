from flask import Flask, render_template, request, redirect, send_file
import os
import cv2
import datetime
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

app = Flask(__name__)
UPLOAD_FOLDER = 'static/uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
patients = []  

def identify_xray_part(image_path):
    img = cv2.imread(image_path, 0)
    if img is None:
        return "Invalid image"
    h, w = img.shape
    if h > 800:
        return "Chest"
    elif h > 600:
        return "Skull"
    else:
        return "Hand"

def get_priority(body_part, injury_type):
    if injury_type.lower() in ["fracture", "dislocation"]:
        return "High"
    elif injury_type.lower() in ["hairline crack"]:
        return "Medium"
    return "Low"

@app.route('/')
def welcome():
    return render_template('login.html')

@app.route('/loginform', methods=['GET', 'POST'])
def loginform():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        user_type = request.form['user']

        if user_type == "doctor" and username == "doctor" and password == "doc123":
            return redirect('/doctor_dashboard')
        elif user_type == "patient" and username == "patient" and password == "pat123":
            return redirect('/upload')
        else:
            return "Invalid credentials"
    return render_template('loginform.html')

@app.route('/upload', methods=['GET', 'POST'])
def upload():
    if request.method == 'POST':
        file = request.files['file']
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(file_path)

        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        body_part = identify_xray_part(file_path)

        patient = {
            "patient_name": request.form['patient_name'],
            "age": request.form['age'],
            "gender": request.form['gender'],
            "visitor": request.form['visitor'],
            "ref_doctor": request.form['ref_doctor'],
            "visit_doctor": request.form['visit_doctor'],
            "hospital": request.form['hospital'],
            "injury_type": request.form['injury_type'],
            "injury_date": request.form['injury_date'],
            "timestamp": timestamp,
            "image": file.filename,
            "part": body_part,
            "priority": get_priority(body_part, request.form['injury_type'])
        }

        patients.append(patient)

        return render_template('result.html', patient=patient, index=len(patients) - 1)
    return render_template('upload.html')

@app.route('/download_pdf/<int:index>')
def download_pdf(index):
    patient = patients[index]
    pdf_path = f"static/pdf/report_{index}.pdf"
    os.makedirs("static/pdf", exist_ok=True)
    c = canvas.Canvas(pdf_path, pagesize=A4)

    c.setFont("Helvetica-Bold", 18)
    c.drawString(180, 800, "AI Patient Scan report")
    c.setFont("Helvetica", 10)
    c.drawString(30, 785, f"Date & Time: {patient['timestamp']}")

    c.setFont("Helvetica", 12)
    y = 760
    for key, label in [
        ('patient_name', 'Patient Name'),
        ('age', 'Age'),
        ('gender', 'Gender'),
        ('visitor', 'Visitor Name'),
        ('ref_doctor', 'Referring Doctor'),
        ('visit_doctor', 'Visiting Doctor'),
        ('hospital', 'Hospital'),
        ('injury_date', 'Date of Injury'),
        ('injury_type', 'Injury Type'),
        ('part', 'Detected Body Part'),
        ('priority', 'Priority Level'),
    ]:
        c.drawString(50, y, f"{label}: {patient[key]}")
        y -= 20

    # Add original and lower contrast X-ray images
    image_path = os.path.join("static/uploads", patient["image"])
    if os.path.exists(image_path):
        c.drawImage(ImageReader(image_path), 50, 350, width=250, height=250)
        c.drawImage(ImageReader(image_path), 320, 350, width=250, height=250, mask='auto')

    c.save()
    return send_file(pdf_path, as_attachment=True)

@app.route('/doctor_dashboard')
def doctor_dashboard():
    return render_template('doctor_dashboard.html', patients=patients)

if __name__ == '__main__':
    app.run(debug=True)

