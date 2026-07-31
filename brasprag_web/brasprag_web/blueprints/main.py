from collections import Counter
from datetime import datetime, timedelta

from flask import Blueprint, render_template
from flask_login import login_required, current_user

from models import FormTemplate, FormSubmission
from utils import requer_permissao, itens_permitidos

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
@login_required
def home():
    perms = itens_permitidos(current_user.role)

    if "Dashboard" in perms:
        return render_dashboard()

    formularios = FormTemplate.query.filter_by(ativo=True).order_by(FormTemplate.ordem).all()
    for formulario in formularios:
        if formulario.nome in perms:
            from flask import redirect, url_for
            return redirect(url_for("forms.preencher", form_id=formulario.id))

    if "Configurações" in perms:
        from flask import redirect, url_for
        return redirect(url_for("admin.usuarios"))

    return render_template("sem_acesso.html")


@main_bp.route("/dashboard")
@login_required
@requer_permissao("Dashboard")
def dashboard():
    return render_dashboard()


def render_dashboard():
    formularios = FormTemplate.query.filter_by(ativo=True).order_by(FormTemplate.ordem).all()

    cartoes = []
    for formulario in formularios:
        total = FormSubmission.query.filter_by(form_template_id=formulario.id).count()
        cartoes.append({"nome": formulario.nome, "total": total, "id": formulario.id})

    recentes = (
        FormSubmission.query.order_by(FormSubmission.criado_em.desc()).limit(10).all()
    )

    return render_template("dashboard.html", cartoes=cartoes, recentes=recentes)


@main_bp.route("/financeiro")
@login_required
@requer_permissao("Financeiro")
def financeiro():
    cancelamento = FormTemplate.query.filter_by(nome="Cancelamento de Contrato").first()

    pendencias = []
    total_cancelamentos = 0

    if cancelamento:
        submissoes = FormSubmission.query.filter_by(form_template_id=cancelamento.id).order_by(
            FormSubmission.criado_em.desc()
        ).all()
        total_cancelamentos = len(submissoes)
        for s in submissoes:
            if (s.dados or {}).get("Há pendência financeira?") == "Sim":
                pendencias.append(s)

    return render_template(
        "financeiro.html",
        pendencias=pendencias,
        total_cancelamentos=total_cancelamentos,
        cancelamento=cancelamento,
    )


@main_bp.route("/bi")
@login_required
@requer_permissao("BI / Indicadores")
def bi():
    formularios = FormTemplate.query.filter_by(ativo=True).order_by(FormTemplate.ordem).all()

    labels_formularios = [f.nome for f in formularios]
    dados_formularios = [
        FormSubmission.query.filter_by(form_template_id=f.id).count() for f in formularios
    ]

    hoje = datetime.utcnow().date()
    dias = [hoje - timedelta(days=i) for i in range(13, -1, -1)]
    contagem_por_dia = Counter()

    limite = hoje - timedelta(days=14)
    recentes = FormSubmission.query.filter(FormSubmission.criado_em >= limite).all()
    for s in recentes:
        contagem_por_dia[s.criado_em.date()] += 1

    labels_dias = [d.strftime("%d/%m") for d in dias]
    dados_dias = [contagem_por_dia.get(d, 0) for d in dias]

    return render_template(
        "bi.html",
        labels_formularios=labels_formularios,
        dados_formularios=dados_formularios,
        labels_dias=labels_dias,
        dados_dias=dados_dias,
    )
