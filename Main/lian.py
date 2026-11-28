# Disionáriu lian: xave -> testu ba lian ida-idak. Uza liuhusi {% t 'xave' %} iha template.
# Dadus iha disionariu.py: (xave, Tetun, Indonesia, English, Português).
from contextvars import ContextVar

from .disionariu import DATA

LIAN_BASE = 'tet'

LISTA_LIAN = [
    ('tet', 'Tetun'),
    ('id', 'Indonesia'),
    ('en', 'English'),
    ('pt', 'Português'),
]

# Kódigu lian Django nian ba mensajem Django (Tetun seidauk iha, uza English)
KODIGU_DJANGO = {'tet': 'en', 'id': 'id', 'en': 'en', 'pt': 'pt'}

_ORDEM = [kodigu for kodigu, _ in LISTA_LIAN]

DISIONARIU = {
    lina[0]: dict(zip(_ORDEM, lina[1:]))
    for lina in DATA
}

# Lian ba requisisaun ne'ebé la'o agora (LianMiddleware mak prense)
lian_request = ContextVar('lian_request', default=LIAN_BASE)


def tradus(xave, kodigu=None):
    kodigu = kodigu or lian_request.get()
    if kodigu not in _ORDEM:
        kodigu = LIAN_BASE
    lina = DISIONARIU.get(xave)
    if lina is None:
        return xave
    return lina.get(kodigu) or lina[LIAN_BASE]
