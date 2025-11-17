# 📄 Document Tampering / Forgery Detection API
(Deep Learning + Computer Vision + Django REST Framework)

An end-to-end document tampering / forgery detection API built using
Django REST Framework, OpenCV, and custom deep-learning models.

This API detects:

✅ Digital tampering
✅ Cut-paste forgeries
✅ Image manipulation
✅ Signature tampering / content modification
✅ AI-generated document edits
✅ Region-level heatmaps (optional)

## ✨ Features

	🧠 Deep Learning–based tampering detection

	🔍 Detects inconsistencies in:

	Noise patterns

	Compression artifacts

	Texture inconsistencies

	Lighting & shadow mismatch

	📂 Upload any document image (JPG, PNG…)

	⚙️ Easy integration with external systems via REST API

	📊 Returns tamper status + confidence score

	🗂 Deletes temporary files after processing

	🚀 Production-ready Django project

## 🧰 Tech Stack

	Component	   Technology
	Backend		   Django REST Framework
	AI Model	   Custom Anti-Forgery Model
	Image Processing   OpenCV, NumPy
	Runtime	           Python 3.11+
        Deployment	   Django / Gunicorn 

## 📦 Installation

1️⃣ Clone the repository
```bash
git clone https://github.com/<your-username>/document_tamper_detection.git
cd document_tamper_detection

2️⃣ Create virtual environment
python -m venv env
source env/bin/activate  # Windows: env\Scripts\activate

3️⃣ Install dependencies
pip install -r requirements.txt

4️⃣ Run Django server
python manage.py runserver

## 🔥 API Usage

POST /api/detect/

Uploads a document image and returns tamper detection result.

Request (Multipart Form Data)
curl -X POST http://127.0.0.1:8000/api/detect/ \
  -F "image=@/path/to/document.jpg"

✅ Successful Response
{
  "success": true,
  "data": [
    {
      "tamper_status": "Tampered",
      "confidence": "92%",
      "document_type": "Document",
      "heatmap_path": "tamperFolder/result_abc123.png"
    }
  ]
}

❌ Error Response
{
  "error": "Field 'image' is required"
}