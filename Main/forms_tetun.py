from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

from .lian import tradus


class ErroTetunMixin:
    """Troka mensajem erro bazeia husi Django ba lian ne'ebé uza-na'in hili (Tetun por defeitu)."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        mensajem = {
            'required': tradus('erro_obrigatoriu'),
            'invalid': tradus('erro_invalidu'),
            'invalid_choice': tradus('erro_hili'),
            'invalid_image': tradus('erro_imajen'),
            'max_length': tradus('erro_max_length'),
            'empty': tradus('erro_file_mamuk'),
            'missing': tradus('erro_file_lakon'),
            'contradiction': tradus('erro_invalidu'),
        }
        for kampu in self.fields.values():
            kampu.error_messages.update(mensajem)


def valida_password(password):
    """validate_password husi Django, maibé ho mensajem erro iha Tetun."""
    try:
        validate_password(password)
    except ValidationError:
        raise ValidationError(tradus('erro_password'))
    return password
