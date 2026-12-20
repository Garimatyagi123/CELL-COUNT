"""Create four local demo accounts with passwords entered interactively.

Do not use demo accounts on a public deployment. This script never stores
plaintext passwords in the source repository.
"""
from getpass import getpass
from app import create_app, db
from app.models import User, AuditLog

PROFILES = [
    ("CELLCOUNT Administrator", "admin@cellcount.test", "admin"),
    ("Image Dataset Manager", "datasetadmin@cellcount.test", "dataset_admin"),
    ("Microscopy Researcher", "researcher@cellcount.test", "researcher"),
    ("Student Researcher", "student@cellcount.test", "student"),
]

app = create_app()
with app.app_context():
    for legacy_user in User.query.filter_by(role="superadmin").all():
        legacy_user.role = "admin"
        db.session.add(AuditLog(user_id=legacy_user.id, action="legacy_role_migrated", detail="superadmin -> admin"))

    admin = None
    for name, email, role in PROFILES:
        password = getpass(f"Set password for {email}: ")
        confirm = getpass("Confirm password: ")
        if len(password) < 12 or password != confirm:
            raise SystemExit("Passwords must match and contain at least 12 characters. No accounts were completed.")
        user = User.query.filter_by(email=email).first()
        if user is None:
            user = User(name=name, email=email, role=role)
            db.session.add(user)
        user.name, user.role, user.active = name, role, True
        user.set_password(password)
        db.session.flush()
        if role == "admin":
            admin = user
        db.session.add(AuditLog(user_id=user.id, action="local_demo_account_seeded", detail=f"Local demo profile configured: {role}"))
    db.session.commit()
    from app.demo_seed import seed_demo_data
    created = seed_demo_data(app, admin)
    print(f"Four local demo accounts configured. New demo experiments: {created}")
