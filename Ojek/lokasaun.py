"""Dadus Munisípiu -> Postu Administrativu -> Suku ba select tinkat iha form driver.
Munisípiu hotu Timor-Leste ho postu administrativu; suku iha Dili de'it (seluk admin aumenta iha menu Lokasaun).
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
    # Munisípiu seluk: postu administrativu de'it, suku/aldeia admin aumenta iha menu Lokasaun
    'Aileu': {'Aileu Vila': [], 'Laulara': [], 'Lequidoe': [], 'Remexio': []},
    'Ainaro': {'Ainaro': [], 'Hatu-Builico': [], 'Hatudo': [], 'Maubisse': []},
    'Atauro': {},
    'Baucau': {'Baguia': [], 'Baucau': [], 'Laga': [], 'Quelicai': [], 'Vemasse': [], 'Venilale': []},
    'Bobonaro': {'Atabae': [], 'Balibo': [], 'Bobonaro': [], 'Cailaco': [], 'Lolotoe': [], 'Maliana': []},
    'Covalima': {'Fatululic': [], 'Fatumean': [], 'Fohorem': [], 'Maucatar': [], 'Suai': [], 'Tilomar': [],
                 'Zumalai': []},
    'Ermera': {'Atsabe': [], 'Ermera': [], 'Hatulia': [], 'Letefoho': [], 'Railaco': []},
    'Lautém': {'Iliomar': [], 'Lautém': [], 'Lospalos': [], 'Luro': [], 'Tutuala': []},
    'Liquiçá': {'Bazartete': [], 'Liquiçá': [], 'Maubara': []},
    'Manatuto': {'Barique': [], 'Laclo': [], 'Laclubar': [], 'Laleia': [], 'Manatuto': [], 'Soibada': []},
    'Manufahi': {'Alas': [], 'Fatuberliu': [], 'Same': [], 'Turiscai': []},
    'Oecusse': {'Nitibe': [], 'Oesilo': [], 'Pante Macassar': [], 'Passabe': []},
    'Viqueque': {'Lacluta': [], 'Ossu': [], 'Uatocarbau': [], 'Uatolari': [], 'Viqueque': []},
}


# ---------- Koordenada aproximadu (lat, lng) sentru area ----------
# Ojek ne'ebé seidauk haruka GPS live tama mapa iha fatin PERKIRAAN tuir alamat rejistu (postu/suku), to'o GPS loos mai.
# Ne'e la'ós GPS: nia sentru area (sala to'o kilómetru balun). Bele hadi'a/aumenta ba suku ida-idak iha SENTRU_SUKU.
# Munisípiu: sentru kapitál munisípiu (aproximadu). Driver seidauk GPS iha munisípiu seluk la tuun iha sentru Dili.
SENTRU_MUNISIPIU = {
    'Dili': (-8.5586, 125.5736),
    'Aileu': (-8.7281, 125.5664),
    'Ainaro': (-8.9922, 125.5083),
    'Atauro': (-8.2500, 125.5800),
    'Baucau': (-8.4667, 126.4500),
    'Bobonaro': (-8.9919, 125.2197),     # Maliana
    'Covalima': (-9.3129, 125.2565),     # Suai
    'Ermera': (-8.7239, 125.4361),       # Gleno
    'Lautém': (-8.5167, 127.0000),       # Lospalos
    'Liquiçá': (-8.5875, 125.3419),
    'Manatuto': (-8.5114, 126.0136),
    'Manufahi': (-9.0000, 125.6500),     # Same
    'Oecusse': (-9.2000, 124.3833),      # Pante Macassar
    'Viqueque': (-8.8583, 126.3647),
}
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
