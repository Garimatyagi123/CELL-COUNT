from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, current_user, login_required
from . import db
from .models import User, AuditLog
bp=Blueprint('auth',__name__,url_prefix='/auth')
@bp.route('/register',methods=['GET','POST'])
def register():
    if request.method=='POST':
        name=request.form.get('name','').strip(); email=request.form.get('email','').strip().lower(); password=request.form.get('password','')
        if not name or '@' not in email or len(password)<10: flash('Enter a valid name/email and password of at least 10 characters.','danger')
        elif User.query.filter_by(email=email).first(): flash('Email already registered.','danger')
        else:
            u=User(name=name,email=email,role='student'); u.set_password(password); db.session.add(u); db.session.flush()
            db.session.add(AuditLog(user_id=u.id,action='register',detail='Student account registered')); db.session.commit()
            flash('Account created. Please sign in.','success'); return redirect(url_for('auth.login'))
    return render_template('auth.html',mode='register')
@bp.route('/login',methods=['GET','POST'])
def login():
    if request.method=='POST':
        u=User.query.filter_by(email=request.form.get('email','').strip().lower()).first()
        if u and u.active and u.check_password(request.form.get('password','')):
            login_user(u); db.session.add(AuditLog(user_id=u.id,action='login')); db.session.commit(); return redirect(url_for('main.dashboard'))
        flash('Invalid credentials or inactive account.','danger')
    return render_template('auth.html',mode='login')
@bp.route('/logout',methods=['POST'])
@login_required
def logout():
    db.session.add(AuditLog(user_id=current_user.id,action='logout')); db.session.commit(); logout_user(); return redirect(url_for('main.index'))
