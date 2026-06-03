import os
from dotenv import load_dotenv
from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException

load_dotenv()


def _client() -> Client:
    return Client(os.getenv("TWILIO_ACCOUNT_SID"), os.getenv("TWILIO_AUTH_TOKEN"))


def _service_sid() -> str:
    return os.getenv("TWILIO_VERIFY_SID")


def send_otp(phone: str) -> dict:
    """Send OTP via Twilio Verify. Phone must be in E.164 format e.g. +923001234567"""
    try:
        verification = _client().verify.v2.services(_service_sid()).verifications.create(
            to=phone,
            channel="sms"
        )
        return {"success": True, "status": verification.status}
    except TwilioRestException as e:
        return {"success": False, "error": str(e.msg)}


def check_otp(phone: str, code: str) -> dict:
    """Verify the OTP code entered by user."""
    try:
        result = _client().verify.v2.services(_service_sid()).verification_checks.create(
            to=phone,
            code=code
        )
        return {"success": result.status == "approved", "status": result.status}
    except TwilioRestException as e:
        return {"success": False, "error": str(e.msg)}
