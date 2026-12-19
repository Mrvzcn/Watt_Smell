"""E-posta gönderimi (şifre sıfırlama). SMTP ayarları server/.env'den okunur.

SMTP ayarlanmamışsa e-posta gönderilmez, içerik sunucu konsoluna yazılır: geliştirmede
sıfırlama bağlantısı oradan kopyalanabilir.
"""
import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr

from server.ayarlar import ayarlar

log = logging.getLogger("wattsmell")


def gonder(alici: str, konu: str, metin: str, html: str | None = None) -> None:
    """Düz metin e-posta gönderir; `html` verilirse e-posta programları HTML hâlini (düğmeli) gösterir."""
    a = ayarlar()
    if not a.smtp_sunucu:
        log.warning("SMTP ayarlı değil; e-posta gönderilmedi.\nKime: %s\nKonu: %s\n%s", alici, konu, metin)
        return
    mesaj = EmailMessage()
    mesaj["From"] = formataddr((a.smtp_gonderen_adi, a.smtp_gonderen or a.smtp_kullanici))
    mesaj["To"] = alici
    mesaj["Subject"] = konu
    mesaj.set_content(metin)
    if html:
        mesaj.add_alternative(html, subtype="html")
    try:
        if a.smtp_port == 465:
            with smtplib.SMTP_SSL(a.smtp_sunucu, a.smtp_port, context=ssl.create_default_context(), timeout=20) as s:
                if a.smtp_kullanici:
                    s.login(a.smtp_kullanici, a.smtp_sifre)
                s.send_message(mesaj)
        else:
            with smtplib.SMTP(a.smtp_sunucu, a.smtp_port, timeout=20) as s:
                s.starttls(context=ssl.create_default_context())
                if a.smtp_kullanici:
                    s.login(a.smtp_kullanici, a.smtp_sifre)
                s.send_message(mesaj)
    except (OSError, smtplib.SMTPException):
        # Kullanıcıya hata göstermiyoruz (e-postanın kayıtlı olup olmadığı belli olmasın); konsola yazılır.
        log.exception("Şifre sıfırlama e-postası gönderilemedi (%s).", alici)
