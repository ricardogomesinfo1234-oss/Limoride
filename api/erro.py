"""Resposta erro API ho formatu ida de'it: {"erro": "testu", "kodigu": "...", "kampu": {...}}.
Aplikasaun Flutter hatudu "erro" direta ba uza-na'in."""
from rest_framework import status
from rest_framework.exceptions import APIException
from rest_framework.response import Response
from rest_framework.views import exception_handler

from Main.lian import tradus


class ErroApi(APIException):
    """Erro ho testu tradus no kodigu badak (ex: 'driver_la_disponivel'), aplikasaun bele hatene razaun."""
    status_code = status.HTTP_400_BAD_REQUEST

    def __init__(self, xave, status_code=None, kodigu=None, kampu=None):
        self.detail = {'erro': tradus(xave), 'kodigu': kodigu or xave}
        if kampu:
            self.detail['kampu'] = kampu
        if status_code:
            self.status_code = status_code


def erro(xave, status_code=400, kodigu=None, kampu=None):
    """Resposta erro direta (laos exception)."""
    dadus = {'erro': tradus(xave), 'kodigu': kodigu or xave}
    if kampu:
        dadus['kampu'] = kampu
    return Response(dadus, status=status_code)


def erro_form(form):
    """Erro husi Django form: mensajem dahuluk iha 'erro', hotu iha 'kampu'."""
    kampu = {k: [str(m) for m in v] for k, v in form.errors.items()}
    primeiru = next((m for v in kampu.values() for m in v), tradus('dadus_la_kompletu'))
    return Response({'erro': primeiru, 'kodigu': 'dadus_la_validu', 'kampu': kampu}, status=400)


def erro_handler(exc, context):
    resposta = exception_handler(exc, context)
    if resposta is None:
        return None
    dadus = resposta.data
    if isinstance(dadus, dict) and 'erro' in dadus:
        return resposta
    if isinstance(dadus, dict) and 'detail' in dadus:
        resposta.data = {'erro': str(dadus['detail']), 'kodigu': getattr(dadus['detail'], 'code', 'erro')}
    elif isinstance(dadus, dict):
        primeiru = next((str(m[0] if isinstance(m, list) else m) for m in dadus.values()), 'erro')
        resposta.data = {'erro': primeiru, 'kodigu': 'dadus_la_validu', 'kampu': dadus}
    else:
        resposta.data = {'erro': str(dadus), 'kodigu': 'erro'}
    return resposta
