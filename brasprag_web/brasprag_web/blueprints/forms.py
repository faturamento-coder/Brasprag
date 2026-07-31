import csv
import io
import os
import secrets
from datetime import datetime

from flask import (
    Blueprint, render_template, request, redirect, url_for,
    flash, send_from_directory, Response, current_app, abort
)
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename

from extensions import db
from models import FormTemplate, FormSubmission, Attachment
from utils import checar_acesso_formulario

forms_bp = Blueprint("forms", __name__)


@forms_bp.route("/formulario/<int:form_id>", methods=["GET", "POST"])
@login_required
def preencher(form_id):
    formulario = FormTemplate.query.get_or_404(form_id)
    checar_acesso_formulario(formulario)
    campos = formulario.campos

    if request.method == "POST":
        dados = {}
        erros = []

        for campo in campos:
            if campo.tipo == "Caixa de Seleção":
                valores = request.form.getlist(f"campo_{campo.id}")
                valor = "; ".join(valores)
                dados[campo.nome] = valor
                if campo.obrigatorio and not valor:
                    erros.append(campo.nome)

            elif campo.tipo == "Anexo":
                arquivo = request.files.get(f"campo_{campo.id}")
                if campo.obrigatorio and (not arquivo or not arquivo.filename):
                    erros.append(campo.nome)

            else:
                valor = request.form.get(f"campo_{campo.id}", "").strip()
                dados[campo.nome] = valor
                if campo.obrigatorio and not valor:
                    erros.append(campo.nome)

        if erros:
            for nome in erros:
                flash(f"Preencha o campo obrigatório: {nome}", "warning")
            return render_template(
                "formulario.html", formulario=formulario, campos=campos, valores=request.form
            )

        protocolo = (
            datetime.now().strftime("%Y%m%d%H%M%S")
            + f"{formulario.id:02d}"
            + secrets.token_hex(2).upper()
        )

        submissao = FormSubmission(
            form_template_id=formulario.id,
            protocolo=protocolo,
            usuario_id=current_user.id,
            dados=dados,
        )
        db.session.add(submissao)
        db.session.flush()

        dados_atualizados = dict(dados)
        for campo in campos:
            if campo.tipo == "Anexo":
                arquivo = request.files.get(f"campo_{campo.id}")
                if arquivo and arquivo.filename:
                    pasta = os.path.join(current_app.config["UPLOAD_FOLDER"], protocolo)
                    os.makedirs(pasta, exist_ok=True)
                    nome_seguro = secure_filename(arquivo.filename)
                    caminho = os.path.join(pasta, nome_seguro)
                    arquivo.save(caminho)

                    db.session.add(
                        Attachment(
                            submission_id=submissao.id,
                            campo_nome=campo.nome,
                            nome_original=arquivo.filename,
                            caminho=caminho,
                        )
                    )
                    dados_atualizados[campo.nome] = arquivo.filename

        submissao.dados = dados_atualizados
        db.session.commit()

        flash(f"{formulario.nome} salvo com sucesso. Protocolo: {protocolo}", "success")
        return redirect(url_for("forms.preencher", form_id=form_id))

    return render_template("formulario.html", formulario=formulario, campos=campos, valores=None)


@forms_bp.route("/formulario/<int:form_id>/respostas")
@login_required
def respostas(form_id):
    formulario = FormTemplate.query.get_or_404(form_id)
    checar_acesso_formulario(formulario)

    busca = request.args.get("q", "").strip()
    submissoes = FormSubmission.query.filter_by(form_template_id=form_id).order_by(
        FormSubmission.criado_em.desc()
    ).all()

    if busca:
        busca_lower = busca.lower()
        submissoes = [
            s for s in submissoes
            if busca_lower in s.protocolo.lower() or busca_lower in str(s.dados).lower()
        ]

    return render_template(
        "respostas.html", formulario=formulario, submissoes=submissoes, busca=busca
    )


@forms_bp.route("/formulario/<int:form_id>/exportar")
@login_required
def exportar_csv(form_id):
    formulario = FormTemplate.query.get_or_404(form_id)
    checar_acesso_formulario(formulario)

    campos_nomes = [c.nome for c in formulario.campos]

    output = io.StringIO()
    writer = csv.writer(output, delimiter=";")
    writer.writerow(["Protocolo", "Data/Hora", "Usuário"] + campos_nomes)

    submissoes = FormSubmission.query.filter_by(form_template_id=form_id).order_by(
        FormSubmission.criado_em
    ).all()

    for s in submissoes:
        linha = [
            s.protocolo,
            s.criado_em.strftime("%d/%m/%Y %H:%M:%S"),
            s.usuario.nome if s.usuario else "",
        ]
        for nome in campos_nomes:
            linha.append((s.dados or {}).get(nome, ""))
        writer.writerow(linha)

    conteudo = "\ufeff" + output.getvalue()
    nome_arquivo = secure_filename(formulario.nome) + ".csv"

    return Response(
        conteudo,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={nome_arquivo}"},
    )


@forms_bp.route("/anexo/<int:attachment_id>")
@login_required
def baixar_anexo(attachment_id):
    anexo = Attachment.query.get_or_404(attachment_id)
    formulario = anexo.submissao.formulario
    checar_acesso_formulario(formulario)

    pasta, nome = os.path.split(anexo.caminho)
    if not os.path.exists(anexo.caminho):
        abort(404)

    return send_from_directory(pasta, nome, as_attachment=True, download_name=anexo.nome_original)
