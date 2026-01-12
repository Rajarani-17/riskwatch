import re
import os
import requests
from flask import Flask, render_template, request
from bs4 import BeautifulSoup
from PIL import Image
import pytesseract

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/uploads'

# Create upload folder if not exists
if not os.path.exists(app.config['UPLOAD_FOLDER']):
    os.makedirs(app.config['UPLOAD_FOLDER'])

def deep_context_analyzer(text, url):
    score = 0
    findings = []
    # Combine everything into one text block for analysis
    full_context = (text + " " + url).lower()

    # --- 1. UPDATED CYBERBULLYING LOGIC (More Flexible) ---
    # Common slurs and insults
    toxic_words = ['loser', 'stupid', 'ugly', 'trash', 'idiot', 'fake', 'fat', 'shame', 'clown', 'worthless', 'kill']
    
    # Targeting pronouns
    targeting_words = ['you', 'u ', 'u r', 'your', 'ur']

    # Logic: If it finds a targeting word AND a toxic word nearby
    has_target = any(w in full_context for w in targeting_words)
    found_toxic = [w for w in toxic_words if w in full_context]

    if found_toxic:
        if has_target:
            score += 60 # Direct attack
            findings.append({
                "issue": "Targeted Cyberbullying",
                "reason": f"System detected an insult '{found_toxic[0]}' directed at the user.",
                "category": "Social Safety"
            })
        else:
            score += 20 # General toxicity
            findings.append({
                "issue": "Potentially Toxic Content",
                "reason": "The content contains offensive language but context is unclear.",
                "category": "Social Safety"
            })

    # --- 2. SCAM LOGIC ---
    scam_keywords = ['free', 'claim', 'winner', 'gift', 'money', 'prize', 'reward', 'invest', 'crypto']
    if any(w in full_context for w in scam_keywords):
        if any(x in full_context for x in ['bit.ly', 'tinyurl', 'now', 'fast', 'hurry']):
            score += 50
            findings.append({"issue": "Social Engineering Trap", "reason": "Combination of scam lure and urgency detected.", "category": "Security"})

    # --- 3. PRIVACY ---
    if re.search(r'\b\d{10}\b', full_context):
        score += 40
        findings.append({"issue": "Privacy Exposure", "reason": "Personal contact number detected.", "category": "Privacy"})

    level = "Safe"
    if score >= 70: level = "Danger"
    elif score >= 35: level = "Warning"
    
    return score, level, findings


def scrape_metadata(url):
    """Mundu manam rasina Real-time Scraper logic"""
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0'}
        response = requests.get(url, headers=headers, timeout=8)
        soup = BeautifulSoup(response.text, 'html.parser')
        title = soup.title.string if soup.title else ""
        meta = soup.find("meta", {"name": "description"})
        desc = meta["content"] if meta else ""
        return f"{title} {desc}", response.url
    except:
        return "", url

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/analyze', methods=['POST'])
def analyze():
    u_input = request.form.get('smart_input', '')
    
    # Feature 1 & 2: URL Scraping and Metadata Analysis
    scraped_text = ""
    final_url = u_input
    if u_input.startswith('http'):
        scraped_text, final_url = scrape_metadata(u_input)

    # Feature 3: OCR (Image Scanning)
    image_text = ""
    if 'image_file' in request.files:
        file = request.files['image_file']
        if file and file.filename != '':
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
            file.save(filepath)
            # OCR logic
            image_text = pytesseract.image_to_string(Image.open(filepath))

    # Combine everything for final decision
    total_text = u_input + " " + scraped_text + " " + image_text
    score, level, findings = deep_context_analyzer(total_text, final_url)
    
    return render_template('result.html', score=score, level=level, findings=findings, ocr_data=image_text)

if __name__ == '__main__':
    app.run(debug=True)