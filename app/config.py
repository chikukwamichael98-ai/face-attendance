from pathlib import Path
from dotenv import load_dotenv
import os

BASE = Path(__file__).resolve().parent.parent
load_dotenv(BASE / '.env')

MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017')
MONGO_DB = os.environ.get('MONGO_DB', 'face_attendance')
EMPLOYEES_COLLECTION = os.environ.get('EMPLOYEES_COLLECTION', 'employees')
ATTENDANCE_COLLECTION = os.environ.get('ATTENDANCE_COLLECTION', 'attendance')
ATTENDANCE_EVENTS_COLLECTION = os.environ.get('ATTENDANCE_EVENTS_COLLECTION', 'attendance_events')
ATTENDANCE_ARCHIVE_COLLECTION = os.environ.get('ATTENDANCE_ARCHIVE_COLLECTION', 'attendance_archive')
FACE_REJECTIONS_COLLECTION = os.environ.get('FACE_REJECTIONS_COLLECTION', 'face_rejections')
EMBEDDINGS_METADATA_COLLECTION = os.environ.get('EMBEDDINGS_METADATA_COLLECTION', 'embeddings_metadata')
SYSTEM_SETTINGS_COLLECTION = os.environ.get('SYSTEM_SETTINGS_COLLECTION', 'system_settings')
AUDIT_LOGS_COLLECTION = os.environ.get('AUDIT_LOGS_COLLECTION', 'audit_logs')

