"""Backend email Django liu husi Brevo HTTP API (https://api.brevo.com/v3/smtp/email).
PythonAnywhere konta gratis: SMTP Gmail taka (la iha allowlist), maibé HTTPS ba api.brevo.com bele.
Uza: BREVO_API_KEY iha .env. send_mail() hanesan uluk; remetente = DEFAULT_FROM_EMAIL (tenke verifika iha Brevo)."""
import json
import urllib.error
import urllib.request
from email.utils import parseaddr

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

URL_BREVO = 'https://api.brevo.com/v3/smtp/email'


class BrevoBackend(BaseEmailBackend):
    def send_messages(self, email_messages):
        haruka = 0
        for mensajem in email_messages:
            try:
                self._haruka(mensajem)
                haruka += 1
            except Exception:
                if not self.fail_silently:
                    raise
        return haruka

    def _haruka(self, mensajem):
        naran, email = parseaddr(mensajem.from_email or settings.DEFAULT_FROM_EMAIL)
        remetente = {'email': email}
        if naran:
            remetente['name'] = naran
        dadus = {
            'sender': remetente,
            'to': [{'email': parseaddr(e)[1]} for e in mensajem.to],
            'subject': mensajem.subject,
            'textContent': mensajem.body,
        }
        if mensajem.cc:
            dadus['cc'] = [{'email': parseaddr(e)[1]} for e in mensajem.cc]
        if mensajem.bcc:
            dadus['bcc'] = [{'email': parseaddr(e)[1]} for e in mensajem.bcc]
        if mensajem.reply_to:
            dadus['replyTo'] = {'email': parseaddr(mensajem.reply_to[0])[1]}
        for konteudu, tipu in getattr(mensajem, 'alternatives', []):
            if tipu == 'text/html':
                dadus['htmlContent'] = konteudu
        pedidu = urllib.request.Request(
            URL_BREVO, data=json.dumps(dadus).encode('utf-8'), method='POST',
            headers={'api-key': settings.BREVO_API_KEY, 'content-type': 'application/json',
                     'accept': 'application/json'})
        try:
            # urllib uza https_proxy (PythonAnywhere gratis) automátiku
            with urllib.request.urlopen(pedidu, timeout=20) as resposta:
                return resposta.status
        except urllib.error.HTTPError as e:
            detalle = e.read()[:300].decode('utf-8', 'replace')
            raise RuntimeError(f'Brevo {e.code}: {detalle}') from e
