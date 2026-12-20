from datetime import datetime, timezone
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from . import db

def now(): return datetime.now(timezone.utc)

class User(UserMixin, db.Model):
    id=db.Column(db.Integer, primary_key=True)
    name=db.Column(db.String(100), nullable=False)
    email=db.Column(db.String(180), unique=True, nullable=False, index=True)
    password_hash=db.Column(db.String(255), nullable=False)
    role=db.Column(db.String(30), nullable=False, default='student')
    active=db.Column(db.Boolean, nullable=False, default=True)
    created_at=db.Column(db.DateTime(timezone=True), default=now)
    def set_password(self,p): self.password_hash=generate_password_hash(p)
    def check_password(self,p): return check_password_hash(self.password_hash,p)

class ImageAsset(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    owner_id=db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    filename=db.Column(db.String(255), nullable=False)
    stored_name=db.Column(db.String(255), nullable=False, unique=True)
    title=db.Column(db.String(180), nullable=False)
    description=db.Column(db.Text, default='')
    width=db.Column(db.Integer); height=db.Column(db.Integer)
    channels=db.Column(db.Integer); bit_depth=db.Column(db.Integer)
    file_size=db.Column(db.Integer)
    created_at=db.Column(db.DateTime(timezone=True), default=now)
    owner=db.relationship('User')

class Experiment(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    user_id=db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False, index=True)
    image_id=db.Column(db.Integer, db.ForeignKey('image_asset.id'), nullable=False)
    name=db.Column(db.String(180), nullable=False)
    method=db.Column(db.String(50), nullable=False)
    threshold=db.Column(db.Integer, default=0)
    min_area=db.Column(db.Integer, default=20)
    max_area=db.Column(db.Integer, default=100000)
    object_count=db.Column(db.Integer, default=0)
    rejected_count=db.Column(db.Integer, default=0)
    mean_area=db.Column(db.Float, default=0)
    execution_ms=db.Column(db.Float, default=0)
    result_json=db.Column(db.Text, default='{}')
    notes=db.Column(db.Text, default='')
    created_at=db.Column(db.DateTime(timezone=True), default=now)
    user=db.relationship('User'); image=db.relationship('ImageAsset')

class AuditLog(db.Model):
    id=db.Column(db.Integer, primary_key=True)
    user_id=db.Column(db.Integer, db.ForeignKey('user.id'))
    action=db.Column(db.String(100), nullable=False)
    detail=db.Column(db.Text, default='')
    created_at=db.Column(db.DateTime(timezone=True), default=now)
