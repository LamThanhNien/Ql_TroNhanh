"""SMS/Email notifier for OTP delivery.

In development: logs OTP to console.
In production: integrate with ESMS.vn, Twilio, or SMTP.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class SMSNotifier:
    async def send_otp(
        self,
        phone: str | None,
        email: str | None,
        otp_code: str,
        message: str,
    ) -> bool:
        """Send OTP via SMS or email. Returns True if sent successfully.

        In dev mode, just logs the OTP to console.
        """
        # DEV MODE: log to console
        logger.info(f"[OTP] {message}")
        logger.info(f"[OTP] Code: {otp_code} → phone={phone}, email={email}")
        print(f"\n{'='*50}")
        print(f"  OTP CODE: {otp_code}")
        print(f"  Phone: {phone}")
        print(f"  Email: {email}")
        print(f"  Message: {message}")
        print(f"{'='*50}\n")

        # TODO: Production implementation
        # Option A: ESMS.vn
        # async with httpx.AsyncClient() as client:
        #     resp = await client.post("https://rest.esms.vn/MainService.svc/json/SendMultipleMessage_V4_post", json={...})
        #
        # Option B: Twilio
        # client = Client(account_sid, auth_token)
        # client.messages.create(body=message, from_="+1...", to=phone)
        #
        # Option C: Email SMTP fallback
        # msg = MIMEText(message)
        # async with aiosmtplib.SMTP(...) as smtp:
        #     await smtp.send_message(msg)

        return True
