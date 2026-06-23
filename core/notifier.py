import logging
import os

try:
    from plyer import notification
    PLYER_AVAILABLE = True
except ImportError:
    PLYER_AVAILABLE = False
    logging.warning("Plyer is not installed. Desktop notifications will be disabled.")

class Notifier:
    """Handles sending desktop notifications when merge operations complete."""
    
    @staticmethod
    def send_notification(title, message):
        """Sends a cross-platform desktop notification if plyer is available."""
        logging.info(f"Notification: {title} - {message}")
        if PLYER_AVAILABLE:
            try:
                # Use a custom icon if we want, but default is fine
                notification.notify(
                    title=title,
                    message=message,
                    app_name="Video Audio Merger",
                    timeout=5
                )
            except Exception as e:
                logging.debug(f"Failed to send desktop notification: {e}")
        else:
            logging.info("Desktop notifications are not supported (plyer package missing or failed to import).")
