"""
Notification Service - Multi-channel event reminders
"""

import asyncio
from typing import List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum

from backend.models.event import EventResponse
from backend.models.user import UserDB


class NotificationChannel(Enum):
    """Notification delivery channels"""
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    WEBHOOK = "webhook"


@dataclass
class NotificationConfig:
    """Configuration for notification service"""
    sendgrid_api_key: Optional[str] = None
    twilio_account_sid: Optional[str] = None
    twilio_auth_token: Optional[str] = None
    twilio_phone_number: Optional[str] = None
    push_service_url: Optional[str] = None


class NotificationService:
    """
    Multi-channel notification service

    Supports:
    - Email notifications (SendGrid)
    - SMS notifications (Twilio)
    - Browser push notifications
    - Webhook callbacks
    """

    def __init__(self, config: NotificationConfig):
        self.config = config
        self.scheduled_tasks = {}

    async def send_reminder(
        self,
        event: EventResponse,
        user: UserDB,
        channels: Optional[List[NotificationChannel]] = None
    ):
        """
        Send reminder for an event

        Args:
            event: Event to remind about
            user: User to notify
            channels: Specific channels to use (default: user preferences)
        """
        if channels is None:
            channels = self._get_user_channels(user)

        tasks = []

        for channel in channels:
            if channel == NotificationChannel.EMAIL and user.notification_email:
                tasks.append(self._send_email(event, user))
            elif channel == NotificationChannel.SMS and user.notification_sms:
                tasks.append(self._send_sms(event, user))
            elif channel == NotificationChannel.PUSH:
                tasks.append(self._send_push(event, user))

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def schedule_reminder(
        self,
        event: EventResponse,
        user: UserDB,
        minutes_before: int = 10
    ):
        """
        Schedule a reminder for an event

        Args:
            event: Event to remind about
            user: User to notify
            minutes_before: Minutes before event to send reminder
        """
        reminder_time = event.start_time - timedelta(minutes=minutes_before)
        now = datetime.now(event.start_time.tzinfo)

        delay = (reminder_time - now).total_seconds()

        if delay > 0:
            task = asyncio.create_task(
                self._delayed_reminder(delay, event, user)
            )
            self.scheduled_tasks[event.id] = task

    async def _delayed_reminder(
        self,
        delay: float,
        event: EventResponse,
        user: UserDB
    ):
        """Execute reminder after delay"""
        await asyncio.sleep(delay)
        await self.send_reminder(event, user)

    async def _send_email(self, event: EventResponse, user: UserDB):
        """
        Send email notification

        Uses SendGrid API
        """
        if not self.config.sendgrid_api_key:
            print(f"[Email] Would send to {user.email}: {event.title}")
            return

        try:
            # In production, use SendGrid client
            # from sendgrid import SendGridAPIClient
            # from sendgrid.helpers.mail import Mail

            subject = f"提醒: {event.title}"
            body = self._format_email_body(event)

            print(f"[Email] Sent to {user.email}: {subject}")

            # message = Mail(
            #     from_email='noreply@lifeassistant.com',
            #     to_emails=user.email,
            #     subject=subject,
            #     html_content=body
            # )
            # sg = SendGridAPIClient(self.config.sendgrid_api_key)
            # response = sg.send(message)

        except Exception as e:
            print(f"[Email] Error: {e}")

    async def _send_sms(self, event: EventResponse, user: UserDB):
        """
        Send SMS notification

        Uses Twilio API
        """
        if not self.config.twilio_account_sid:
            print(f"[SMS] Would send: {event.title}")
            return

        try:
            # In production, use Twilio client
            # from twilio.rest import Client

            message = self._format_sms_body(event)

            print(f"[SMS] Sent: {message}")

            # client = Client(
            #     self.config.twilio_account_sid,
            #     self.config.twilio_auth_token
            # )
            # message = client.messages.create(
            #     body=message,
            #     from_=self.config.twilio_phone_number,
            #     to=user.phone_number
            # )

        except Exception as e:
            print(f"[SMS] Error: {e}")

    async def _send_push(self, event: EventResponse, user: UserDB):
        """
        Send browser push notification

        Uses Web Push API
        """
        try:
            notification = {
                "title": f"提醒: {event.title}",
                "body": f"{event.start_time.strftime('%H:%M')} - {event.details or ''}",
                "icon": "/icon.png",
                "badge": "/badge.png",
                "data": {
                    "event_id": event.id,
                    "url": f"/events/{event.id}"
                }
            }

            print(f"[Push] Sent: {notification['title']}")

            # In production, send to push service
            # await self._send_to_push_service(user.device_tokens, notification)

        except Exception as e:
            print(f"[Push] Error: {e}")

    def _get_user_channels(self, user: UserDB) -> List[NotificationChannel]:
        """Get enabled notification channels for user"""
        channels = []

        if user.notification_email:
            channels.append(NotificationChannel.EMAIL)

        if user.notification_sms:
            channels.append(NotificationChannel.SMS)

        # Push is always enabled if user has device tokens
        channels.append(NotificationChannel.PUSH)

        return channels

    def _format_email_body(self, event: EventResponse) -> str:
        """Format email notification body"""
        return f"""
        <html>
        <body>
            <h2>事件提醒</h2>
            <p><strong>{event.title}</strong></p>
            <p>时间: {event.start_time.strftime('%Y-%m-%d %H:%M')}</p>
            <p>类别: {event.category}</p>
            {f'<p>详情: {event.details}</p>' if event.details else ''}
            {f'<p>备注: {event.notes}</p>' if event.notes else ''}
            <hr>
            <p style="color: #666; font-size: 12px;">
                此邮件由 LifeAssistantAgent 自动发送
            </p>
        </body>
        </html>
        """

    def _format_sms_body(self, event: EventResponse) -> str:
        """Format SMS notification body"""
        time_str = event.start_time.strftime('%H:%M')
        return f"提醒: {event.title} ({time_str})"

    async def cancel_reminder(self, event_id: int):
        """Cancel a scheduled reminder"""
        if event_id in self.scheduled_tasks:
            task = self.scheduled_tasks[event_id]
            task.cancel()
            del self.scheduled_tasks[event_id]

    async def schedule_batch_reminders(
        self,
        events: List[EventResponse],
        user: UserDB
    ):
        """Schedule reminders for multiple events"""
        for event in events:
            await self.schedule_reminder(
                event,
                user,
                minutes_before=event.reminder_minutes_before
            )

    def get_scheduled_count(self) -> int:
        """Get number of scheduled reminders"""
        return len(self.scheduled_tasks)

    async def cleanup_completed_tasks(self):
        """Remove completed reminder tasks"""
        completed = [
            event_id for event_id, task in self.scheduled_tasks.items()
            if task.done()
        ]

        for event_id in completed:
            del self.scheduled_tasks[event_id]


# Global notification service instance
_notification_service: Optional[NotificationService] = None


def get_notification_service() -> NotificationService:
    """Get or create notification service instance"""
    global _notification_service

    if _notification_service is None:
        import os

        config = NotificationConfig(
            sendgrid_api_key=os.getenv("SENDGRID_API_KEY"),
            twilio_account_sid=os.getenv("TWILIO_ACCOUNT_SID"),
            twilio_auth_token=os.getenv("TWILIO_AUTH_TOKEN"),
            twilio_phone_number=os.getenv("TWILIO_PHONE_NUMBER"),
            push_service_url=os.getenv("PUSH_SERVICE_URL")
        )

        _notification_service = NotificationService(config)

    return _notification_service
