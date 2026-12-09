"""Email temporáriu (disposable / temp mail): la simu ba rejistu kliente.
Lista domínio + liafuan ne'ebé baibain iha servisu email temporáriu (10minutemail, mailinator, yopmail...)."""

DOMINIU = {
    '10minutemail.com', '10minutemail.net', '10minutemail.co.uk', '10minemail.com', '20minutemail.com',
    '30minutemail.com', '60minutemail.com', '123-m.com', '1secmail.com', '1secmail.net', '1secmail.org',
    'anonbox.net', 'anonymbox.com', 'armyspy.com', 'bccto.me', 'binkmail.com', 'bobmail.info', 'burnermail.io',
    'byom.de', 'chacuo.net', 'cool.fr.nf', 'courriel.fr.nf', 'cuvox.de', 'dayrep.com', 'deadaddress.com',
    'despam.it', 'devnullmail.com', 'discard.email', 'discardmail.com', 'discardmail.de', 'dispostable.com',
    'dodgit.com', 'dropmail.me', 'dunflimblag.mailexpire.com', 'einrot.com', 'emailondeck.com',
    'emailfake.com', 'emailtemporanea.com', 'emailtemporanea.net', 'emailtemporar.ro', 'emltmp.com',
    'fakeinbox.com', 'fakemail.net', 'fakemailgenerator.com', 'fastacura.com', 'filzmail.com', 'fleckens.hu',
    'getairmail.com', 'getnada.com', 'gishpuppy.com', 'grr.la', 'guerrillamail.biz', 'guerrillamail.com',
    'guerrillamail.de', 'guerrillamail.info', 'guerrillamail.net', 'guerrillamail.org', 'guerrillamailblock.com',
    'gustr.com', 'harakirimail.com', 'hide.biz.st', 'hmamail.com', 'inboxbear.com', 'inboxkitten.com',
    'incognitomail.org', 'jetable.org', 'jourrapide.com', 'kasmail.com', 'kurzepost.de', 'lroid.com',
    'mail-temp.com', 'mail.tm', 'mail7.io', 'mailcatch.com', 'maildrop.cc', 'mailexpire.com', 'mailforspam.com',
    'mailinator.com', 'mailinator.net', 'mailinator2.com', 'mailmoat.com', 'mailnesia.com', 'mailnull.com',
    'mailpoof.com', 'mailsac.com', 'mailtemp.net', 'mailtothis.com', 'meltmail.com', 'minuteinbox.com',
    'mintemail.com', 'moakt.com', 'mohmal.com', 'mt2015.com', 'mvrht.com', 'mytemp.email', 'mytrashmail.com',
    'nada.email', 'neverbox.com', 'no-spam.ws', 'nomail.xl.cx', 'nospam.ze.tc', 'nowmymail.com', 'objectmail.com',
    'onetimeemail.org', 'owlymail.com', 'pokemail.net', 'proxymail.eu', 'rcpt.at', 'rhyta.com', 'rppkn.com',
    'sharklasers.com', 'shieldemail.com', 'slopsbox.com', 'smashmail.de', 'snakemail.com', 'sogetthis.com',
    'spam4.me', 'spambog.com', 'spambox.us', 'spamex.com', 'spamfree24.org', 'spamgourmet.com', 'spamhole.com',
    'spaml.com', 'spammotel.com', 'spamspot.com', 'superrito.com', 'teleworm.us', 'temp-mail.com',
    'temp-mail.io', 'temp-mail.org', 'temp-mail.ru', 'tempail.com', 'tempemail.co', 'tempemail.com',
    'tempemail.net', 'tempinbox.com', 'tempm.com', 'tempmail.com', 'tempmail.de', 'tempmail.dev',
    'tempmail.net', 'tempmail.plus', 'tempmailaddress.com', 'tempmailo.com', 'tempr.email', 'thankyou2010.com',
    'throwam.com', 'throwawayemail.com', 'throwawaymail.com', 'tmail.ws', 'tmailinator.com', 'tmpbox.net',
    'tmpmail.net', 'tmpmail.org', 'trash-mail.com', 'trash-mail.de', 'trash2009.com', 'trashmail.at',
    'trashmail.com', 'trashmail.de', 'trashmail.io', 'trashmail.me', 'trashmail.net', 'trashmail.ws',
    'trashymail.com', 'trbvm.com', 'tyldd.com', 'uroid.com', 'vomoto.com', 'wegwerfmail.de', 'wegwerfmail.net',
    'wegwerfmail.org', 'yepmail.net', 'yopmail.com', 'yopmail.fr', 'yopmail.net', 'zetmail.com', 'zippymail.info',
    'zoemail.org', 'emailnax.com', 'tempmailer.com', 'luxusmail.org', 'cyclelove.cc', 'vintomaper.com',
    'wireconnected.com', 'inboxallure.com', 'tempmail.us.com', 'crankymonkey.info', 'mailto.plus', 'fexpost.com',
    'fexbox.org', 'mailbox.in.ua', 'rover.info', 'chitthi.in', 'any.pink', 'merepost.com', 'tempmail.email',
}

# Liafuan iha domínio ne'ebé hatudu email temporáriu (ex. "tempmail-xyz.com", "my10minutemail.net")
LIAFUAN = ('tempmail', 'temp-mail', 'tempemail', 'tmpmail', 'trashmail', 'throwaway', 'disposable',
           'guerrillamail', 'mailinator', 'yopmail', '10minute', 'minutemail', 'fakemail', 'fakeinbox',
           'spambox', 'burnermail', 'getnada', 'maildrop', 'mailnesia', 'sharklasers')


def email_temporariu(email):
    """True bainhira email mai husi servisu email temporáriu (inklui subdomínio, ex. x.mailinator.com)."""
    dominiu = (email or '').rsplit('@', 1)[-1].strip().lower().rstrip('.')
    if not dominiu:
        return False
    partes = dominiu.split('.')
    for i in range(len(partes) - 1):
        if '.'.join(partes[i:]) in DOMINIU:
            return True
    return any(l in dominiu for l in LIAFUAN)
