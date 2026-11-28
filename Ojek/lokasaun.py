"""Dadus Munisípiu -> Postu Administrativu -> Suku ba select tinkat iha form driver.
Agora Dili de'it. Atu aumenta munisípiu seluk, tau de'it iha dicionáriu ne'e.
Aldeia la iha lista: prense rasik.
"""

LOKASAUN = {
    'Dili': {
        'Atauro': ['Beloi', 'Biqueli', 'Macadade', 'Maquili', 'Vila Maumeta'],
        'Cristo Rei': ['Balibar', 'Becora', 'Camea', 'Hera', 'Madohi'],
        'Dom Aleixo': ['Bairro Pite', 'Bebonuk', 'Comoro', 'Fatuhada', 'Kampung Alor'],
        'Metinaro': ['Bahu', 'Dilor', 'Meti Aut'],
        'Nain Feto': ['Acadiru Hun', 'Bemori', 'Bidau Lecidere', 'Bidau Santana', 'Santa Cruz'],
        'Vera Cruz': ['Caicoli', 'Colmera', 'Gricenfor', 'Lahane Ocidental', 'Lahane Oriental',
                      'Mascarenhas', 'Motael', 'Vila Verde'],
    },
}


# ---------- Koordenada aproximadu (lat, lng) sentru area ----------
# Ojek ne'ebé seidauk haruka GPS live tama mapa iha fatin PERKIRAAN tuir alamat rejistu (postu/suku), to'o GPS loos mai.
# Ne'e la'ós GPS: nia sentru area (sala to'o kilómetru balun). Bele hadi'a/aumenta ba suku ida-idak iha SENTRU_SUKU.
SENTRU_MUNISIPIU = {'Dili': (-8.5586, 125.5736)}
SENTRU_POSTU = {
    ('Dili', 'Atauro'): (-8.2500, 125.5800),
    ('Dili', 'Cristo Rei'): (-8.5500, 125.6150),
    ('Dili', 'Dom Aleixo'): (-8.5580, 125.5350),
    ('Dili', 'Metinaro'): (-8.4900, 125.7000),
    ('Dili', 'Nain Feto'): (-8.5650, 125.5850),
    ('Dili', 'Vera Cruz'): (-8.5560, 125.5700),
}
SENTRU_SUKU = {}   # ex: ('Dili', 'Dom Aleixo', 'Comoro'): (-8.545, 125.523)
SENTRU_DEFAULT = SENTRU_MUNISIPIU['Dili']


def sentru_area(municipiu='', postu='', suku=''):
    """Koordenada aproximadu husi alamat: suku -> postu -> munisípiu -> sentru Dili (default)."""
    return (SENTRU_SUKU.get((municipiu, postu, suku))
            or SENTRU_POSTU.get((municipiu, postu))
            or SENTRU_MUNISIPIU.get(municipiu)
            or SENTRU_DEFAULT)
