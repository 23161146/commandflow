"""Servicio de correo: SMTP de pruebas (Mailpit) y un doble en memoria para tests."""
import os
import smtplib
from email.message import EmailMessage


class SMTPMailer:
    def __init__(self, host=None, port=None, sender="commandflow@localhost"):
        self.host = host or os.getenv("SMTP_HOST", "localhost")
        self.port = int(port or os.getenv("SMTP_PORT", "1025"))
        self.sender = sender

    def send(self, to, body):
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = self.sender, to, "Mensaje de CommandFlow"
        msg.set_content(body)
        with smtplib.SMTP(self.host, self.port, timeout=5) as smtp:
            smtp.send_message(msg)


class MemoryMailer:
    """Guarda los correos en una lista (útil para pruebas)."""

    def __init__(self, fail=False):
        self.sent, self.fail = [], fail

    def send(self, to, body):
        if self.fail:
            raise ConnectionError("servidor SMTP no disponible")
        self.sent.append({"to": to, "body": body})
