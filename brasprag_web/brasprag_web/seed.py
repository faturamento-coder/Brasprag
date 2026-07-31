from extensions import db
from models import Role, User, FormTemplate, FormField, PAGINAS_FIXAS


FORMULARIOS_INICIAIS = {
    "Nova Venda": {
        "descricao": "Preencha os dados da nova venda.",
        "campos": [
            {"nome": "E-mail", "tipo": "Texto Curto", "obrigatorio": True, "opcoes": [], "secao": "Identificação"},
            {"nome": "Nome do Cliente", "tipo": "Texto Curto", "obrigatorio": True, "opcoes": [], "secao": "Cliente"},
            {"nome": "CNPJ", "tipo": "Texto Curto", "obrigatorio": True, "opcoes": [], "secao": "Cliente"},
            {"nome": "Regional", "tipo": "Caixa de Seleção", "obrigatorio": False, "opcoes": ["CE", "RN", "PE"], "secao": "Venda"},
        ],
    },
    "Cancelamento de Contrato": {
        "descricao": "Preencha os dados para solicitação de cancelamento.",
        "campos": [
            {"nome": "E-mail do Solicitante", "tipo": "Texto Curto", "obrigatorio": True, "opcoes": [], "secao": "Identificação"},
            {"nome": "Cliente / Razão Social", "tipo": "Texto Curto", "obrigatorio": True, "opcoes": [], "secao": "Cliente"},
            {"nome": "CNPJ / CPF", "tipo": "Texto Curto", "obrigatorio": True, "opcoes": [], "secao": "Cliente"},
            {"nome": "Contrato", "tipo": "Texto Curto", "obrigatorio": False, "opcoes": [], "secao": "Contrato"},
            {"nome": "Motivo do Cancelamento", "tipo": "Lista Suspensa", "obrigatorio": True,
             "opcoes": ["Solicitação do cliente", "Inadimplência", "Encerramento de atividade", "Troca de fornecedor", "Outro"],
             "secao": "Cancelamento"},
            {"nome": "Data Solicitada para Cancelamento", "tipo": "Data", "obrigatorio": True, "opcoes": [], "secao": "Cancelamento"},
            {"nome": "Há pendência financeira?", "tipo": "Sim/Não", "obrigatorio": True, "opcoes": ["Sim", "Não"], "secao": "Financeiro"},
            {"nome": "Observações", "tipo": "Texto Longo", "obrigatorio": False, "opcoes": [], "secao": "Observações"},
            {"nome": "Anexo", "tipo": "Anexo", "obrigatorio": False, "opcoes": [], "secao": "Anexos"},
        ],
    },
    "Atualização Cadastral": {
        "descricao": "Preencha os dados para atualização cadastral.",
        "campos": [
            {"nome": "E-mail do Solicitante", "tipo": "Texto Curto", "obrigatorio": True, "opcoes": [], "secao": "Identificação"},
            {"nome": "Cliente / Razão Social", "tipo": "Texto Curto", "obrigatorio": True, "opcoes": [], "secao": "Cliente"},
            {"nome": "CNPJ / CPF", "tipo": "Texto Curto", "obrigatorio": True, "opcoes": [], "secao": "Cliente"},
            {"nome": "Tipo de Atualização", "tipo": "Múltipla Escolha", "obrigatorio": True,
             "opcoes": ["Endereço", "E-mail", "Telefone", "Responsável Financeiro", "Responsável Operacional", "Dados Fiscais", "Outro"],
             "secao": "Atualização"},
            {"nome": "Informação Atual", "tipo": "Texto Longo", "obrigatorio": False, "opcoes": [], "secao": "Atualização"},
            {"nome": "Nova Informação", "tipo": "Texto Longo", "obrigatorio": True, "opcoes": [], "secao": "Atualização"},
            {"nome": "Observações", "tipo": "Texto Longo", "obrigatorio": False, "opcoes": [], "secao": "Observações"},
            {"nome": "Anexo Comprobatório", "tipo": "Anexo", "obrigatorio": False, "opcoes": [], "secao": "Anexos"},
        ],
    },
}

PERFIS_INICIAIS = {
    "Administrador": PAGINAS_FIXAS + list(FORMULARIOS_INICIAIS.keys()),
    "Operacional": ["Nova Venda", "Cancelamento de Contrato", "Atualização Cadastral"],
    "Financeiro": ["Dashboard", "Financeiro", "BI / Indicadores"],
}

USUARIOS_INICIAIS = {
    "admin": {"senha": "123456", "perfil": "Administrador", "nome": "Administrador"},
    "operacional": {"senha": "123456", "perfil": "Operacional", "nome": "Operacional"},
    "financeiro": {"senha": "123456", "perfil": "Financeiro", "nome": "Financeiro"},
}


def seed_inicial():
    """Roda apenas se o banco estiver vazio. Recria os dados equivalentes ao app antigo."""
    if Role.query.first() is not None:
        return  # já existe dado, não sobrescreve nada

    roles = {}
    for nome_perfil, permissoes in PERFIS_INICIAIS.items():
        role = Role(nome=nome_perfil, permissoes=permissoes)
        db.session.add(role)
        roles[nome_perfil] = role

    db.session.flush()

    for username, dados in USUARIOS_INICIAIS.items():
        user = User(
            username=username,
            nome=dados["nome"],
            role_id=roles[dados["perfil"]].id,
            ativo=True,
        )
        user.set_senha(dados["senha"])
        db.session.add(user)

    for ordem, (nome_form, config) in enumerate(FORMULARIOS_INICIAIS.items()):
        template = FormTemplate(nome=nome_form, descricao=config["descricao"], ordem=ordem)
        db.session.add(template)
        db.session.flush()

        for ordem_campo, campo in enumerate(config["campos"]):
            db.session.add(
                FormField(
                    form_template_id=template.id,
                    nome=campo["nome"],
                    tipo=campo["tipo"],
                    obrigatorio=campo["obrigatorio"],
                    opcoes=campo["opcoes"],
                    secao=campo["secao"],
                    ordem=ordem_campo,
                )
            )

    db.session.commit()
