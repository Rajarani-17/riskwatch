import os
import re
from flask import Flask, render_template, request
from PIL import Image
import pytesseract
pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

app = Flask(__name__)

def check_risk(text, link):
    score = 0
    reasons = []
    
    # 1. Text Analysis (PII & Risks)
    if re.search(r'\b\d{10}\b', text):
        score += 40
        reasons.append("Phone number detected (Privacy Risk)")
    if re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text):
        score += 30
        reasons.append("Email detected (Stalking Risk)")
    
    # 2. Link Analysis
    if link:
        if any(x in link for x in ["bit.ly", "tinyurl", "t.co"]):
            score += 50
            reasons.append("Shortened link (Potential Phishing)")
        elif "http://" in link:
            score += 20
            reasons.append("Insecure connection (HTTP)")

    return min(score, 100), reasons

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    user_text = request.form.get('user_text', '')
    user_link = request.form.get('user_link', '')
    image_file = request.files.get('user_image')
    
    # Image Risk Analysis
    image_reasons = []
    image_score = 0
    if image_file and image_file.filename != '':
        try:
            img = Image.open(image_file)
            extracted_text = pytesseract.image_to_string(img)
            # Extracted text ni kuda risk check chestunnam
            img_risk_score, img_reasons = check_risk(extracted_text, "")
            image_score = img_risk_score
            image_reasons = [f"In Image: {r}" for r in img_reasons]
        except Exception as e:
            image_reasons.append("Could not process image text.")

    # Combined Results
    text_score, text_reasons = check_risk(user_text, user_link)
    total_score = min(text_score + image_score, 100)
    all_reasons = text_reasons + image_reasons

    level = "Low"
    if total_score >= 70: level = "High"
    elif total_score >= 35: level = "Medium"

    return render_template('result.html', score=total_score, level=level, reasons=all_reasons)

if __name__ == '__main__':
    app.run(debug=True)