# Voice Code-Switching System

## Install

```bash
pip install -r requirements.txt

#jalankan Backend
uvicorn app.main:app --reload

#jalankan Frontend
python gradio_app/app.py

#jalankan Pipeline
python run_pipeline.py

#Evaluasi
python evaluate.py


---

# Cara Install

## 1. Buat Virtual Environment

```bash
python -m venv env

#aktifkan
env\Scripts\activate

#cara jalanin backend
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

#cara jalankan pipeline analisis
python analysis_pipeline.py

#cara evaluasi
python evaluate.py
