from datetime import datetime

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db


# Páginas do sistema que não são formulários dinâmicos (módulos fixos).
PAGINAS_FIXAS = ["Dashboard", "Financeiro", "BI / Indicadores", "Configurações"]

TIPOS_CAMPO = [
    "Texto Curto",
    "Texto Longo",
    "Número",
    "Data",
    "Lista Suspensa",
    "Sim/Não",
    "Múltipla Escolha",
    "Caixa de Seleção",
    "Anexo",
]

TIPOS_COM_OPCOES = ["Lista Suspensa", "Sim/Não", "Múltipla Escolha", "Caixa de Seleção"]


class Role(db.Model):
    __tablename__ = "roles"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(50), unique=True, nullable=False)
    permissoes = db.Column(db.JSON, default=list)  # lista de nomes: páginas fixas + formulários

    usuarios = db.relationship("User", backref="role", lazy=True)

    def tem_permissao(self, item):
        return item in (self.permissoes or [])


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    nome = db.Column(db.String(100))
    senha_hash = db.Column(db.String(255), nullable=False)
    ativo = db.Column(db.Boolean, default=True)
    role_id = db.Column(db.Integer, db.ForeignKey("roles.id"))
    criado_em = db.Column(db.DateTime, default=datetime.utcnow)

    def set_senha(self, senha):
        self.senha_hash = generate_password_hash(senha)

    def checar_senha(self, senha):
        return check_password_hash(self.senha_hash, senha)

    @property
    def perfil(self):
        return self.role.nome if self.role else None

    def get_id(self):
        return str(self.id)


class FormTemplate(db.Model):
    __tablename__ = "form_templates"

    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), unique=True, nullable=False)
    descricao = db.Column(db.String(255))
    ativo = db.Column(db.Boolean, default=True)
    ordem = db.Column(db.Integer, default=0)
    criado_em = db.Column(db.DateTime, default=datetime.utcnow)

    campos = db.relationship(
        "FormField",
        backref="formulario",
        cascade="all, delete-orphan",
        order_by="FormField.ordem",
    )
    respostas = db.relationship(
        "FormSubmission", backref="formulario", cascade="all, delete-orphan"
    )


class FormField(db.Model):
    __tablename__ = "form_fields"

    id = db.Column(db.Integer, primary_key=True)
    form_template_id = db.Column(db.Integer, db.ForeignKey("form_templates.id"), nullable=False)
    nome = db.Column(db.String(150), nullable=False)
    tipo = db.Column(db.String(50), nullable=False)
    obrigatorio = db.Column(db.Boolean, default=False)
    opcoes = db.Column(db.JSON, default=list)
    secao = db.Column(db.String(100))
    ordem = db.Column(db.Integer, default=0)


class FormSubmission(db.Model):
    __tablename__ = "form_submissions"

    id = db.Column(db.Integer, primary_key=True)
    form_template_id = db.Column(db.Integer, db.ForeignKey("form_templates.id"), nullable=False)
    protocolo = db.Column(db.String(30), unique=True, nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey("users.id"))
    dados = db.Column(db.JSON, default=dict)
    criado_em = db.Column(db.DateTime, default=datetime.utcnow)

    usuario = db.relationship("User")
    anexos = db.relationship("Attachment", backref="submissao", cascade="all, delete-orphan")


class Attachment(db.Model):
    __tablename__ = "attachments"

    id = db.Column(db.Integer, primary_key=True)
    submission_id = db.Column(db.Integer, db.ForeignKey("form_submissions.id"), nullable=False)
    campo_nome = db.Column(db.String(150))
    nome_original = db.Column(db.String(255))
    caminho = db.Column(db.String(500))
