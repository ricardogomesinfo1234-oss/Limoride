"""Kria xave VAPID ba Web Push no rai iha .env (dala ida de'it). Xave privadu la hatudu iha ekran."""
import base64
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from django.conf import settings
from django.core.management.base import BaseCommand


def _b64(dadus):
    return base64.urlsafe_b64encode(dadus).rstrip(b'=').decode()


class Command(BaseCommand):
    help = 'Kria xave VAPID (Web Push) no hatama iha .env se seidauk iha.'

    def handle(self, *args, **opsi):
        env = Path(settings.BASE_DIR) / '.env'
        isi = env.read_text(encoding='utf-8') if env.exists() else ''
        if 'VAPID_PRIVATE_KEY=' in isi:
            self.stdout.write('Xave VAPID iha ona iha .env, la troka (subskrisaun tuan sei la\'o).')
            return
        privadu = ec.generate_private_key(ec.SECP256R1())
        xave_privadu = _b64(privadu.private_numbers().private_value.to_bytes(32, 'big'))
        xave_publiku = _b64(privadu.public_key().public_bytes(
            serialization.Encoding.X962, serialization.PublicFormat.UncompressedPoint))
        with env.open('a', encoding='utf-8') as f:
            if isi and not isi.endswith('\n'):
                f.write('\n')
            f.write(f'VAPID_PUBLIC_KEY={xave_publiku}\nVAPID_PRIVATE_KEY={xave_privadu}\n')
        self.stdout.write(self.style.SUCCESS('Xave VAPID rai ona iha .env. Reload web app atu ativa Web Push.'))
