import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    # IMPORTANTE: troque essa chave por algo aleatório e secreto antes de colocar em produção.
    SECRET_KEY = os.environ.get("SECRET_KEY", "brasprag-troque-esta-chave-em-producao")

    # Em produção (Render/Railway), aponte DATABASE_URL para o disco persistente
    # ou para um banco Postgres gerenciado. Localmente, usa um arquivo SQLite comum.
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'brasprag.db')}"
    )
    # Render/Railway fornecem a URL do Postgres como "postgres://", mas o SQLAlchemy
    # moderno exige "postgresql://". Corrige automaticamente se for o caso.
    if SQLALCHEMY_DATABASE_URI.startswith("postgres://"):
        SQLALCHEMY_DATABASE_URI = SQLALCHEMY_DATABASE_URI.replace(
            "postgres://", "postgresql://", 1
        )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Em produção, aponte para uma pasta dentro do disco persistente,
    # ex: UPLOAD_FOLDER=/var/data/uploads
    UPLOAD_FOLDER = os.environ.get("UPLOAD_FOLDER", os.path.join(BASE_DIR, "uploads"))
    MAX_CONTENT_LENGTH = 25 * 1024 * 1024  # 25 MB por upload

    # Nome e cores da marca, usados no template base
    NOME_SISTEMA = "Central Brasprag"

