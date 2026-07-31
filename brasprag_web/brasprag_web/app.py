import os

from flask import Flask

from config import Config
from extensions import db, login_manager, csrf


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Faça login para continuar."
    login_manager.login_message_category = "info"
    csrf.init_app(app)

    from models import User

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    from blueprints.auth import auth_bp
    from blueprints.main import main_bp
    from blueprints.forms import forms_bp
    from blueprints.admin import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(forms_bp)
    app.register_blueprint(admin_bp)

    @app.context_processor
    def inject_globals():
        from flask_login import current_user
        from utils import itens_permitidos
        from models import FormTemplate

        permissoes_atuais = []
        formularios_menu = []

        if current_user.is_authenticated and current_user.role:
            permissoes_atuais = itens_permitidos(current_user.role)
            todos_formularios = FormTemplate.query.filter_by(ativo=True).order_by(
                FormTemplate.ordem
            ).all()
            formularios_menu = [f for f in todos_formularios if f.nome in permissoes_atuais]

        return dict(
            nome_sistema=app.config["NOME_SISTEMA"],
            permissoes_atuais=permissoes_atuais,
            formularios_menu=formularios_menu,
        )

    with app.app_context():
        db.create_all()
        from seed import seed_inicial
        seed_inicial()

    return app


app = create_app()

if __name__ == "__main__":
    porta = int(os.environ.get("PORT", 5000))
    app.run(debug=False, host="0.0.0.0", port=porta)
