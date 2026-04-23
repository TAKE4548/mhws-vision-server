import sqlite3
import uuid
from datetime import datetime

db_path = "c:\\Users\\audih\\ws\\hogehoge\\mhws-vision-server\\talisman_vision.db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

capture_id = "mock_001"
job_id = "verify_job"

# Insert mock job
cursor.execute("INSERT OR IGNORE INTO analysis_jobs (job_id, status, progress, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
               (job_id, "completed", 1.0, datetime.utcnow().isoformat(), datetime.utcnow().isoformat()))

# Insert mock talisman
# Table schema: id, capture_id, job_id, rarity, slots, skills, slots_crop_b64, confidence, validation_status, image_url, created_at
cursor.execute("""
    INSERT OR IGNORE INTO talismans 
    (capture_id, job_id, rarity, slots, skills, confidence, validation_status, image_url, created_at) 
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
""", (
    capture_id, 
    job_id, 
    10, 
    '[3, 2, 1]', 
    '[{"name": "Attack Boost", "level": 3, "confidence": 0.99}]', 
    0.98, 
    'valid', 
    '/assets/crops/mock_001.webp', 
    datetime.utcnow().isoformat()
))

conn.commit()
conn.close()
print("Mock data inserted.")
