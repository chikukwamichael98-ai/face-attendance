"""Notification utilities: SMTP email and Twilio SMS (if configured).

Environment variables used:
- SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, SMTP_FROM
- TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM
- ADMIN_EMAILS (comma-separated)
"""
import os
import logging
from typing import List, Optional, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)

# Email (SMTP)
SMTP_HOST = os.environ.get('SMTP_HOST')
SMTP_PORT = int(os.environ.get('SMTP_PORT', 587))
SMTP_USER = os.environ.get('SMTP_USER')
SMTP_PASS = os.environ.get('SMTP_PASS')
SMTP_FROM = os.environ.get('SMTP_FROM')

# Twilio
TWILIO_ACCOUNT_SID = os.environ.get('TWILIO_ACCOUNT_SID')
TWILIO_AUTH_TOKEN = os.environ.get('TWILIO_AUTH_TOKEN')
TWILIO_FROM = os.environ.get('TWILIO_FROM')

ADMIN_EMAILS = [e.strip() for e in os.environ.get('ADMIN_EMAILS', '').split(',') if e.strip()]


def send_email(to: List[str], subject: str, body: str) -> bool:
    """Send email via SMTP. Returns True on success.
    Falls back to logging if SMTP not configured.
    """
    if not SMTP_HOST or not SMTP_FROM:
        logger.info("SMTP not configured, email fallback: subject=%s to=%s", subject, to)
        logger.info(body)
        return False
    try:
        import smtplib
        from email.message import EmailMessage

        msg = EmailMessage()
        msg['Subject'] = subject
        msg['From'] = SMTP_FROM
        msg['To'] = ', '.join(to)
        msg.set_content(body)

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as s:
            s.starttls()
            if SMTP_USER and SMTP_PASS:
                s.login(SMTP_USER, SMTP_PASS)
            s.send_message(msg)
        logger.info('Sent email to %s: %s', to, subject)
        return True
    except Exception as e:
        logger.exception('Failed to send email: %s', e)
        return False


def send_sms(to: List[str], body: str) -> bool:
    """Send SMS using Twilio if configured. Returns True on success.
    Falls back to logging if Twilio not configured.
    """
    if not (TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_FROM):
        logger.info('Twilio not configured, SMS fallback to log: to=%s', to)
        logger.info(body)
        return False
    try:
        from twilio.rest import Client
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        for number in to:
            client.messages.create(body=body, from_=TWILIO_FROM, to=number)
        logger.info('Sent SMS to %s', to)
        return True
    except Exception as e:
        logger.exception('Failed to send SMS: %s', e)
        return False


def notify_absent(employee: dict, admins: Optional[List[str]] = None):
    """Notify employee and admins about absence. Employee should contain 'email' and/or 'phone'."""
    subject = f"Absence notice: {employee.get('name') or employee.get('_id')}"
    body = f"Employee {employee.get('name') or employee.get('_id')} was marked absent today."\
           f"\nEmployee ID: {employee.get('_id')}"

    recipients = []
    if employee.get('email'):
        recipients.append(employee.get('email'))
    # notify admins too
    admin_emails = admins or ADMIN_EMAILS
    if admin_emails:
        recipients.extend(admin_emails)

    if recipients:
        send_email(recipients, subject, body)
    # SMS
    phones = []
    if employee.get('phone'):
        phones.append(employee.get('phone'))
    if phones:
        send_sms(phones, body)


def notify_late(employee: dict, timestamp, minutes_late: float, admins: Optional[List[str]] = None):
    subject = f"Late arrival: {employee.get('name') or employee.get('_id')}"
    body = f"Employee {employee.get('name') or employee.get('_id')} arrived late.\nEmployee ID: {employee.get('_id')}\nTime: {timestamp}\nMinutes late: {minutes_late:.1f}"
    recipients = []
    if employee.get('email'):
        recipients.append(employee.get('email'))
    admin_emails = admins or ADMIN_EMAILS
    if admin_emails:
        recipients.extend(admin_emails)
    if recipients:
        send_email(recipients, subject, body)
    phones = []
    if employee.get('phone'):
        phones.append(employee.get('phone'))
    if phones:
        send_sms(phones, body)


def notify_camera_offline(camera_id: str, error_message: str, consecutive_failures: int, admins: Optional[List[str]] = None):
    """Notify admins when a camera goes offline."""
    subject = f"🚨 CRITICAL: Camera Offline - {camera_id}"
    body = f"""Camera Health Alert - CRITICAL
    
Camera ID: {camera_id}
Status: OFFLINE
Error: {error_message}
Consecutive Failures: {consecutive_failures}
Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

Action Required: Please check the camera connection and configuration immediately.
This may affect attendance monitoring for the associated area.
"""
    
    admin_emails = admins or ADMIN_EMAILS
    if admin_emails:
        send_email(admin_emails, subject, body)
        logger.info(f"Sent camera offline alert for {camera_id} to admins")


def notify_camera_degraded(camera_id: str, issue: str, metrics: Dict[str, Any], admins: Optional[List[str]] = None):
    """Notify admins when a camera performance is degraded."""
    subject = f"⚠️ WARNING: Camera Performance Degraded - {camera_id}"
    body = f"""Camera Health Alert - WARNING
    
Camera ID: {camera_id}
Status: DEGRADED
Issue: {issue}
Response Time: {metrics.get('response_time_ms', 'N/A')}ms
Frame Rate: {metrics.get('frame_rate', 'N/A')} FPS
Resolution: {metrics.get('resolution', 'N/A')}
Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

The camera is accessible but experiencing performance issues.
Please investigate to prevent potential service disruption.
"""
    
    admin_emails = admins or ADMIN_EMAILS
    if admin_emails:
        send_email(admin_emails, subject, body)
        logger.info(f"Sent camera degraded alert for {camera_id} to admins")


def notify_camera_recovered(camera_id: str, downtime_minutes: float, admins: Optional[List[str]] = None):
    """Notify admins when a camera recovers from offline/degraded status."""
    subject = f"✅ INFO: Camera Recovered - {camera_id}"
    body = f"""Camera Health Alert - RECOVERY
    
Camera ID: {camera_id}
Status: ONLINE
Downtime: {downtime_minutes:.1f} minutes
Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

The camera has recovered and is now operating normally.
"""
    
    admin_emails = admins or ADMIN_EMAILS
    if admin_emails:
        send_email(admin_emails, subject, body)
        logger.info(f"Sent camera recovery notification for {camera_id} to admins")


def notify_multiple_cameras_offline(offline_cameras: List[str], admins: Optional[List[str]] = None):
    """Notify admins when multiple cameras are offline simultaneously."""
    subject = f"🚨 CRITICAL: Multiple Cameras Offline ({len(offline_cameras)})"
    body = f"""Camera Health Alert - CRITICAL SYSTEM ISSUE
    
Number of Offline Cameras: {len(offline_cameras)}
Affected Cameras: {', '.join(offline_cameras)}
Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

URGENT: Multiple cameras are offline simultaneously.
This may indicate a network issue or system-wide problem.
Immediate investigation required.
"""
    
    admin_emails = admins or ADMIN_EMAILS
    if admin_emails:
        send_email(admin_emails, subject, body)
        logger.warning(f"Sent multiple cameras offline alert: {offline_cameras}")

