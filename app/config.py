from pathlib import Path
from dotenv import load_dotenv
import os

BASE = Path(__file__).resolve().parent.parent
load_dotenv(BASE / '.env')

MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017')
MONGO_DB = os.environ.get('MONGO_DB', 'face_attendance')
EMPLOYEES_COLLECTION = os.environ.get('EMPLOYEES_COLLECTION', 'employees')
ATTENDANCE_COLLECTION = os.environ.get('ATTENDANCE_COLLECTION', 'attendance')
