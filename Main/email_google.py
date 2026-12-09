"""Backend email Django liu husi Google Apps Script (GRATIS, la presiza kartaun / selu).
PythonAnywhere konta gratis: SMTP Gmail taka, maibé HTTPS ba script.google.com bele.
Script (Main/email_google_script.gs) la'o iha konta Gmail rasik no haruka email ho MailApp (~100 email/loron).
Uza: GOOGLE_SCRIPT_URL (URL Web app) no GOOGLE_SCRIPT_SEGREDU iha .env."""
import json
import urllib.error
import urllib.request
from email.utils import parseaddr

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend


class GoogleScriptBackend(BaseEmailBackend):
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
        naran = parseaddr(mensajem.from_email or settings.DEFAULT_FROM_EMAIL)[0] or 'LIMORIDE'
        dadus = {
            'segredu': settings.GOOGLE_SCRIPT_SEGREDU,
            'naran': naran,
            'to': ','.join(parseaddr(e)[1] for e in mensajem.to),
            'subject': mensajem.subject,
            'text': mensajem.body,
        }
        if mensajem.cc:
            dadus['cc'] = ','.join(parseaddr(e)[1] for e in mensajem.cc)
        if mensajem.bcc:
            dadus['bcc'] = ','.join(parseaddr(e)[1] for e in mensajem.bcc)
        if mensajem.reply_to:
            dadus['replyTo'] = parseaddr(mensajem.reply_to[0])[1]
        for konteudu, tipu in getattr(mensajem, 'alternatives', []):
            if tipu == 'text/html':
                dadus['html'] = konteudu
        pedidu = urllib.request.Request(
            settings.GOOGLE_SCRIPT_URL, data=json.dumps(dadus).encode('utf-8'), method='POST',
            headers={'content-type': 'application/json'})
        try:
            # Google haruka 302 ba script.googleusercontent.com (urllib tuir automátiku; uza https_proxy)
            with urllib.request.urlopen(pedidu, timeout=30) as resposta:
                testu = resposta.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            raise RuntimeError(f'Google Script {e.code}: {e.read()[:300].decode("utf-8", "replace")}') from e
        try:
            rezultadu = json.loads(testu)
        except ValueError:
            raise RuntimeError('Google Script la fó JSON: verifika Deploy > Web app > "Who has access: Anyone" '
                               f'no URL remata ho /exec. Resposta: {testu[:200]}')
        self.rezultadu_ikus = rezultadu        # ex. {'ok': True, 'resta': 87} (resta = kuota email ohin)
        if not rezultadu.get('ok'):
            raise RuntimeError(f'Google Script erro: {rezultadu.get("erro", rezultadu)}')
        return True
