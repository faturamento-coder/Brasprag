from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user

from extensions import db
from models import User, Role, FormTemplate, FormField, PAGINAS_FIXAS, TIPOS_CAMPO, TIPOS_COM_OPCOES
from utils import requer_permissao

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


# -------------------- USUÁRIOS --------------------

@admin_bp.route("/usuarios", methods=["GET", "POST"])
@login_required
@requer_permissao("Configurações")
def usuarios():
    roles = Role.query.order_by(Role.nome).all()

    if request.method == "POST":
        user_id = request.form.get("user_id")
        username = request.form.get("username", "").strip()
        nome = request.form.get("nome", "").strip()
        senha = request.form.get("senha", "").strip()
        role_id = request.form.get("role_id")
        ativo = request.form.get("ativo") == "on"

        if not username or not role_id:
            flash("Informe usuário e perfil.", "warning")
            return redirect(url_for("admin.usuarios"))

        if user_id:
            user = User.query.get_or_404(int(user_id))
            existente = User.query.filter(User.username == username, User.id != user.id).first()
            if existente:
                flash("Já existe outro usuário com esse nome de login.", "warning")
                return redirect(url_for("admin.usuarios"))
            user.username = username
            user.nome = nome or username
            user.role_id = int(role_id)
            user.ativo = ativo
            if senha:
                user.set_senha(senha)
            flash("Usuário atualizado com sucesso.", "success")
        else:
            if User.query.filter_by(username=username).first():
                flash("Já existe um usuário com esse nome de login.", "warning")
                return redirect(url_for("admin.usuarios"))
            if not senha:
                flash("Informe uma senha para o novo usuário.", "warning")
                return redirect(url_for("admin.usuarios"))
            user = User(username=username, nome=nome or username, role_id=int(role_id), ativo=ativo)
            user.set_senha(senha)
            db.session.add(user)
            flash("Usuário criado com sucesso.", "success")

        db.session.commit()
        return redirect(url_for("admin.usuarios"))

    lista_usuarios = User.query.order_by(User.username).all()
    editar_id = request.args.get("editar")
    usuario_edicao = User.query.get(int(editar_id)) if editar_id else None

    return render_template(
        "admin/usuarios.html",
        usuarios=lista_usuarios,
        roles=roles,
        usuario_edicao=usuario_edicao,
    )


@admin_bp.route("/usuarios/<int:user_id>/excluir", methods=["POST"])
@login_required
@requer_permissao("Configurações")
def excluir_usuario(user_id):
    user = User.query.get_or_404(user_id)

    if user.username == "admin":
        flash("O usuário admin não pode ser excluído.", "warning")
        return redirect(url_for("admin.usuarios"))

    if user.id == current_user.id:
        flash("Você não pode excluir o próprio usuário logado.", "warning")
        return redirect(url_for("admin.usuarios"))

    db.session.delete(user)
    db.session.commit()
    flash("Usuário excluído.", "success")
    return redirect(url_for("admin.usuarios"))


# -------------------- PERFIS E PERMISSÕES --------------------

@admin_bp.route("/perfis", methods=["GET", "POST"])
@login_required
@requer_permissao("Configurações")
def perfis():
    formularios = FormTemplate.query.order_by(FormTemplate.ordem).all()
    todos_itens = PAGINAS_FIXAS + [f.nome for f in formularios]

    if request.method == "POST":
        acao = request.form.get("acao")

        if acao == "novo_perfil":
            nome = request.form.get("nome_perfil", "").strip()
            if not nome:
                flash("Informe o nome do novo perfil.", "warning")
            elif Role.query.filter_by(nome=nome).first():
                flash("Já existe um perfil com esse nome.", "warning")
            else:
                db.session.add(Role(nome=nome, permissoes=[]))
                db.session.commit()
                flash("Perfil criado. Agora marque as permissões dele.", "success")
            return redirect(url_for("admin.perfis"))

        if acao == "salvar_permissoes":
            role_id = request.form.get("role_id")
            role = Role.query.get_or_404(int(role_id))
            selecionados = request.form.getlist("permissoes")
            role.permissoes = selecionados
            db.session.commit()
            flash(f"Permissões do perfil '{role.nome}' atualizadas.", "success")
            return redirect(url_for("admin.perfis"))

        if acao == "excluir_perfil":
            role_id = request.form.get("role_id")
            role = Role.query.get_or_404(int(role_id))
            if role.nome == "Administrador":
                flash("O perfil Administrador não pode ser excluído.", "warning")
            elif role.usuarios:
                flash("Não é possível excluir um perfil que tem usuários vinculados.", "warning")
            else:
                db.session.delete(role)
                db.session.commit()
                flash("Perfil excluído.", "success")
            return redirect(url_for("admin.perfis"))

    roles = Role.query.order_by(Role.nome).all()
    return render_template("admin/perfis.html", roles=roles, todos_itens=todos_itens)


# -------------------- FORMULÁRIOS (CRIAR / GERENCIAR) --------------------

@admin_bp.route("/formularios", methods=["GET", "POST"])
@login_required
@requer_permissao("Configurações")
def formularios():
    if request.method == "POST":
        nome = request.form.get("nome", "").strip()
        descricao = request.form.get("descricao", "").strip()

        if not nome:
            flash("Informe o nome do formulário.", "warning")
        elif FormTemplate.query.filter_by(nome=nome).first():
            flash("Já existe um formulário com esse nome.", "warning")
        else:
            maior_ordem = db.session.query(db.func.max(FormTemplate.ordem)).scalar() or 0
            novo = FormTemplate(nome=nome, descricao=descricao, ordem=maior_ordem + 1)
            db.session.add(novo)
            db.session.commit()
            flash(
                f"Formulário '{nome}' criado. Agora adicione os campos e libere o acesso "
                "na aba Perfis e Permissões.",
                "success",
            )
            return redirect(url_for("admin.campos_formulario", form_id=novo.id))

    lista = FormTemplate.query.order_by(FormTemplate.ordem).all()
    return render_template("admin/formularios.html", formularios=lista)


@admin_bp.route("/formularios/<int:form_id>/excluir", methods=["POST"])
@login_required
@requer_permissao("Configurações")
def excluir_formulario(form_id):
    formulario = FormTemplate.query.get_or_404(form_id)
    nome = formulario.nome

    # remove o formulário das permissões de todos os perfis
    for role in Role.query.all():
        if role.permissoes and nome in role.permissoes:
            role.permissoes = [p for p in role.permissoes if p != nome]

    db.session.delete(formulario)
    db.session.commit()
    flash(f"Formulário '{nome}' excluído (junto com as respostas salvas).", "success")
    return redirect(url_for("admin.formularios"))


@admin_bp.route("/formularios/<int:form_id>/campos", methods=["GET", "POST"])
@login_required
@requer_permissao("Configurações")
def campos_formulario(form_id):
    formulario = FormTemplate.query.get_or_404(form_id)

    if request.method == "POST":
        campo_id = request.form.get("campo_id")
        nome = request.form.get("nome", "").strip()
        secao = request.form.get("secao", "").strip()
        tipo = request.form.get("tipo")
        obrigatorio = request.form.get("obrigatorio") == "on"
        opcoes_texto = request.form.get("opcoes", "").strip()

        if not nome:
            flash("Informe o nome do campo.", "warning")
            return redirect(url_for("admin.campos_formulario", form_id=form_id))

        opcoes = []
        if tipo in TIPOS_COM_OPCOES:
            opcoes = [o.strip() for o in opcoes_texto.split(";") if o.strip()]
            if len(opcoes) < 2:
                flash("Informe pelo menos duas opções, separadas por ponto e vírgula.", "warning")
                return redirect(url_for("admin.campos_formulario", form_id=form_id))

        if campo_id:
            campo = FormField.query.get_or_404(int(campo_id))
            campo.nome = nome
            campo.secao = secao
            campo.tipo = tipo
            campo.obrigatorio = obrigatorio
            campo.opcoes = opcoes
            flash("Campo atualizado.", "success")
        else:
            maior_ordem = db.session.query(db.func.max(FormField.ordem)).filter_by(
                form_template_id=form_id
            ).scalar() or 0
            db.session.add(
                FormField(
                    form_template_id=form_id,
                    nome=nome,
                    secao=secao,
                    tipo=tipo,
                    obrigatorio=obrigatorio,
                    opcoes=opcoes,
                    ordem=maior_ordem + 1,
                )
            )
            flash("Campo adicionado.", "success")

        db.session.commit()
        return redirect(url_for("admin.campos_formulario", form_id=form_id))

    campos = formulario.campos
    return render_template(
        "admin/formulario_campos.html",
        formulario=formulario,
        campos=campos,
        tipos_campo=TIPOS_CAMPO,
        tipos_com_opcoes=TIPOS_COM_OPCOES,
    )


@admin_bp.route("/formularios/campos/<int:campo_id>/excluir", methods=["POST"])
@login_required
@requer_permissao("Configurações")
def excluir_campo(campo_id):
    campo = FormField.query.get_or_404(campo_id)
    form_id = campo.form_template_id
    db.session.delete(campo)
    db.session.commit()
    flash("Campo excluído.", "success")
    return redirect(url_for("admin.campos_formulario", form_id=form_id))


@admin_bp.route("/formularios/campos/<int:campo_id>/mover/<direcao>", methods=["POST"])
@login_required
@requer_permissao("Configurações")
def mover_campo(campo_id, direcao):
    campo = FormField.query.get_or_404(campo_id)
    campos = FormField.query.filter_by(form_template_id=campo.form_template_id).order_by(
        FormField.ordem
    ).all()

    indice = campos.index(campo)
    alvo = indice - 1 if direcao == "cima" else indice + 1

    if 0 <= alvo < len(campos):
        campos[indice].ordem, campos[alvo].ordem = campos[alvo].ordem, campos[indice].ordem
        db.session.commit()

    return redirect(url_for("admin.campos_formulario", form_id=campo.form_template_id))
