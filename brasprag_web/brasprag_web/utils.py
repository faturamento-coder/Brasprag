from functools import wraps

from flask import abort
from flask_login import current_user


def requer_permissao(item):
    """Decorator: exige que o usuário logado tenha o item (página fixa ou nome de formulário)
    liberado no perfil dele."""

    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)
            role = current_user.role
            if not role or not role.tem_permissao(item):
                abort(403)
            return f(*args, **kwargs)

        return wrapped

    return decorator


def checar_acesso_formulario(form_template):
    role = current_user.role
    if not role or not role.tem_permissao(form_template.nome):
        abort(403)


def itens_permitidos(role):
    """Retorna a lista de permissões do perfil, ou lista vazia."""
    return role.permissoes if role and role.permissoes else []
