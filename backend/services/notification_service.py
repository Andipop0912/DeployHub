from app.models.notification_event import NotificationEvent
import datetime

class NotificationService:
    @staticmethod
    def notify(db, event_type: str, message: str, application_id: int = None, deployment_server_id: int = None):
        """
        Persists a system notification event to the database.
        """
        event = NotificationEvent(
            event_type=event_type,
            message=message,
            application_id=application_id,
            deployment_server_id=deployment_server_id,
            created_at=datetime.datetime.now(datetime.timezone.utc)
        )
        db.add(event)
        db.commit()
        return event
