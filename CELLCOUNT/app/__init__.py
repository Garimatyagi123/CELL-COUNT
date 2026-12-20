import os
from pathlib import Path
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from dotenv import load_dotenv

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()

def create_app(test_config=None):
    load_dotenv()
    app = Flask(__name__, instance_relative_config=True)
    app.config.update(
        SECRET_KEY=os.getenv('SECRET_KEY', 'dev-only-change-this-key-before-deployment'),
        SQLALCHEMY_DATABASE_URI=os.getenv('DATABASE_URL', 'sqlite:///cellcount.db'),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        MAX_CONTENT_LENGTH=int(os.getenv('MAX_CONTENT_LENGTH_MB', '25')) * 1024 * 1024,
        UPLOAD_FOLDER=str(Path(app.instance_path) / 'uploads'),
        OUTPUT_FOLDER=str(Path(app.instance_path) / 'outputs'),
    )
    if test_config: app.config.update(test_config)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    Path(app.config['UPLOAD_FOLDER']).mkdir(parents=True, exist_ok=True)
    Path(app.config['OUTPUT_FOLDER']).mkdir(parents=True, exist_ok=True)
    db.init_app(app); login_manager.init_app(app); csrf.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message_category = 'warning'
    from .models import User, ImageAsset, Experiment
    from .auth import bp as auth_bp
    from .routes import bp as main_bp
    from .admin import bp as admin_bp
    app.register_blueprint(auth_bp); app.register_blueprint(main_bp); app.register_blueprint(admin_bp)
    @login_manager.user_loader
    def load_user(user_id): return db.session.get(User, int(user_id))
    with app.app_context(): db.create_all()
    @app.cli.command('create-admin')
    def create_admin():
        import click
        name=click.prompt('Name'); email=click.prompt('Email').lower().strip()
        password=click.prompt('Password', hide_input=True, confirmation_prompt=True)
        if len(password)<12: raise click.ClickException('Use at least 12 characters.')
        if User.query.filter_by(email=email).first(): raise click.ClickException('Email already exists.')
        user=User(name=name,email=email,role='admin'); user.set_password(password)
        db.session.add(user); db.session.commit(); click.echo('Administrator account created.')
        from .demo_seed import seed_demo_data
        created=seed_demo_data(app, user)
        click.echo(f'Loaded {created} precomputed demo experiments.')

    @app.cli.command('seed-demo-data')
    def seed_demo_command():
        """Load the shared sample image library and completed demonstration analyses."""
        import click
        from .demo_seed import seed_demo_data
        owner=User.query.filter_by(role='admin', active=True).order_by(User.id.asc()).first()
        if not owner:
            raise click.ClickException('Create an Administrator first with: flask --app run.py create-admin')
        created=seed_demo_data(app, owner)
        click.echo(f'Loaded {created} demo experiments. Demo images are shared with all signed-in roles.')
    return app
