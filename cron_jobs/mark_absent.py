"""Simple cron job: mark employees absent if no attendance record for today."""
from pymongo import MongoClient
from datetime import datetime, timedelta
import os
import logging

logger = logging.getLogger(__name__)


def mark_absent(mongo_uri=None, mongo_db=None):
    mongo_uri = mongo_uri or os.environ.get('MONGO_URI', 'mongodb://localhost:27017')
    mongo_db = mongo_db or os.environ.get('MONGO_DB', 'face_attendance')
    client = MongoClient(mongo_uri)
    db = client[mongo_db]
    emp_col = db['employees']
    att_col = db['attendance']
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    from app.notifications import notify_absent

    for emp in emp_col.find():
        has = att_col.find_one({'employee_id': emp['_id'], 'timestamp': {'$gte': today_start}})
        if not has:
            # mark absent in a separate collection
            db['absent'].update_one({'_id': emp['_id']}, {'$set': {'name': emp.get('name'), 'date': today_start}}, upsert=True)
            print('Marked absent:', emp.get('name'))
            try:
                notify_absent(emp)
            except Exception as e:
                print('Failed to notify for absent:', emp.get('name'), e)


if __name__ == '__main__':
    mark_absent()
