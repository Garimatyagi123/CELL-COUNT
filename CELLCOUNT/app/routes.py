import os, uuid, json, io
from sqlalchemy import or_
from pathlib import Path
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app, send_from_directory, abort, jsonify, make_response
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from PIL import Image
import tifffile
from . import db
from .models import ImageAsset, Experiment, AuditLog
from .analysis import analyse_image
from .permissions import roles_required, can_view_experiment
bp=Blueprint('main',__name__)
ALLOWED={'.png','.jpg','.jpeg','.tif','.tiff'}
def safe_image(path):
    try:
        with Image.open(path) as im: im.verify()
        return True
    except Exception: return False
@bp.route('/')
def index(): return render_template('landing.html')
@bp.route('/dashboard')
@login_required
def dashboard():
    q=ImageAsset.query
    if current_user.role not in ('admin','dataset_admin'): q=q.filter(or_(ImageAsset.owner_id==current_user.id, ImageAsset.title.like('DEMO - %')))
    images=q.order_by(ImageAsset.created_at.desc()).limit(8).all()
    eq=Experiment.query
    if current_user.role not in ('admin',): eq=eq.filter(or_(Experiment.user_id==current_user.id, Experiment.name.like('DEMO - %')))
    experiments=eq.order_by(Experiment.created_at.desc()).limit(6).all()
    return render_template('dashboard.html',images=images,experiments=experiments,image_count=q.count(),experiment_count=eq.count())
@bp.route('/library')
@login_required
def library():
    q=ImageAsset.query
    if current_user.role not in ('admin','dataset_admin'): q=q.filter(or_(ImageAsset.owner_id==current_user.id, ImageAsset.title.like('DEMO - %')))
    images=q.order_by(ImageAsset.created_at.desc()).all()
    return render_template('library.html',images=images)
@bp.route('/upload',methods=['GET','POST'])
@roles_required('admin','dataset_admin','researcher','student')
def upload():
    if request.method=='POST':
        f=request.files.get('image'); title=request.form.get('title','').strip() or 'Untitled microscopy image'
        if not f or not f.filename: flash('Choose an image first.','danger'); return redirect(url_for('main.upload'))
        ext=Path(f.filename).suffix.lower()
        if ext not in ALLOWED: flash('Supported formats: PNG, JPG, TIFF.','danger'); return redirect(url_for('main.upload'))
        stored=uuid.uuid4().hex+ext; path=Path(current_app.config['UPLOAD_FOLDER'])/stored; f.save(path)
        if not safe_image(path): path.unlink(missing_ok=True); flash('The uploaded file is not a valid readable image.','danger'); return redirect(url_for('main.upload'))
        try:
            with Image.open(path) as im: width,height=im.size; channels=len(im.getbands()); bits=im.getextrema(); bit_depth=16 if '16' in im.mode else 8
            if width*height>40000000: raise ValueError('Image dimensions exceed the 40-megapixel safety limit.')
        except Exception as e: path.unlink(missing_ok=True); flash(str(e),'danger'); return redirect(url_for('main.upload'))
        asset=ImageAsset(owner_id=current_user.id,filename=secure_filename(f.filename),stored_name=stored,title=title,description=request.form.get('description',''),width=width,height=height,channels=channels,bit_depth=bit_depth,file_size=path.stat().st_size)
        db.session.add(asset); db.session.add(AuditLog(user_id=current_user.id,action='image_uploaded',detail=title)); db.session.commit()
        flash('Image uploaded successfully. Original file preserved.','success'); return redirect(url_for('main.analyse',image_id=asset.id))
    return render_template('upload.html')
@bp.route('/image/<int:image_id>')
@login_required
def image_file(image_id):
    asset=db.session.get(ImageAsset,image_id)
    if not asset: abort(404)
    if current_user.role not in ('admin','dataset_admin') and asset.owner_id!=current_user.id and not asset.title.startswith('DEMO - '): abort(403)
    return send_from_directory(current_app.config['UPLOAD_FOLDER'],asset.stored_name)
@bp.route('/analyse/<int:image_id>',methods=['GET','POST'])
@login_required
def analyse(image_id):
    asset=db.session.get(ImageAsset,image_id)
    if not asset: abort(404)
    if current_user.role not in ('admin','dataset_admin') and asset.owner_id!=current_user.id and not asset.title.startswith('DEMO - '): abort(403)
    result=None
    if request.method=='POST':
        method=request.form.get('method','otsu'); threshold=int(request.form.get('threshold',110)); min_area=max(1,int(request.form.get('min_area',20))); max_area=max(min_area,int(request.form.get('max_area',100000))); blur=int(request.form.get('blur',3))
        try:
            data=analyse_image(Path(current_app.config['UPLOAD_FOLDER'])/asset.stored_name,method,threshold,min_area,max_area,blur)
            token=uuid.uuid4().hex
            import cv2
            outdir=Path(current_app.config['OUTPUT_FOLDER'])/token; outdir.mkdir(parents=True,exist_ok=True)
            cv2.imwrite(str(outdir/'mask.png'),data['mask']); cv2.imwrite(str(outdir/'annotated.png'),data['annotated']); cv2.imwrite(str(outdir/'overlay.png'),data['overlay'])
            exp=Experiment(user_id=current_user.id,image_id=asset.id,name=request.form.get('experiment_name','Cell detection analysis').strip() or 'Cell detection analysis',method=method,threshold=threshold,min_area=min_area,max_area=max_area,object_count=data['count'],rejected_count=data['rejected'],mean_area=data['mean_area'],execution_ms=data['execution_ms'],result_json=json.dumps({'objects':data['objects'],'histogram':data['histogram'],'output_token':token}),notes=request.form.get('notes',''))
            db.session.add(exp); db.session.add(AuditLog(user_id=current_user.id,action='analysis_run',detail=f'Image {asset.id}; {data["count"]} objects')); db.session.commit()
            result={'experiment':exp,'data':data,'token':token}
        except Exception as e: flash(f'Analysis failed: {e}','danger')
    return render_template('analyse.html',asset=asset,result=result)
@bp.route('/output/<token>/<filename>')
@login_required
def output_file(token,filename):
    exp=Experiment.query.filter(Experiment.result_json.contains(token)).first_or_404()
    if not can_view_experiment(exp): abort(403)
    if filename not in ('mask.png','annotated.png','overlay.png'): abort(404)
    return send_from_directory(Path(current_app.config['OUTPUT_FOLDER'])/token,filename)
@bp.route('/experiments')
@login_required
def experiments():
    q=Experiment.query
    if current_user.role not in ('admin',): q=q.filter(or_(Experiment.user_id==current_user.id, Experiment.name.like('DEMO - %')))
    return render_template('experiments.html',experiments=q.order_by(Experiment.created_at.desc()).all())
@bp.route('/experiment/<int:experiment_id>')
@login_required
def experiment_detail(experiment_id):
    exp=db.session.get(Experiment,experiment_id)
    if not exp: abort(404)
    if not can_view_experiment(exp): abort(403)
    data=json.loads(exp.result_json or '{}')
    return render_template('experiment_detail.html',exp=exp,data=data)
@bp.route('/experiment/<int:experiment_id>/report')
@login_required
def report(experiment_id):
    exp=db.session.get(Experiment,experiment_id)
    if not exp: abort(404)
    if not can_view_experiment(exp): abort(403)
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import mm
    buf=io.BytesIO(); doc=SimpleDocTemplate(buf,pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=18*mm,bottomMargin=18*mm)
    s=getSampleStyleSheet(); story=[Paragraph('CELLCOUNT — Microscopy Analysis Report',s['Title']),Spacer(1,8),Paragraph(f'Experiment: {exp.name}',s['Heading2']),Paragraph(f'Image: {exp.image.title} | Researcher: {exp.user.name}',s['BodyText']),Spacer(1,10)]
    rows=[['Metric','Result'],['Segmentation method',exp.method],['Detected objects',str(exp.object_count)],['Rejected objects',str(exp.rejected_count)],['Mean object area',f'{exp.mean_area:.2f} px²'],['Execution time',f'{exp.execution_ms:.2f} ms'],['Minimum area',str(exp.min_area)],['Maximum area',str(exp.max_area)]]
    t=Table(rows,colWidths=[65*mm,95*mm]); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#27213f')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.4,colors.grey),('PADDING',(0,0),(-1,-1),7)])); story.extend([t,Spacer(1,12),Paragraph('Methodological note',s['Heading3']),Paragraph('Detected objects are image-analysis candidates, not automatically verified biological cells. Results depend on image quality, segmentation settings and manual validation. Pixel measurements are reported because physical calibration was not supplied.',s['BodyText']),Spacer(1,10),Paragraph('Research notes: '+(exp.notes or 'None supplied.'),s['BodyText'])]); doc.build(story)
    response=make_response(buf.getvalue()); response.headers['Content-Type']='application/pdf'; response.headers['Content-Disposition']=f'attachment; filename=cellcount_experiment_{exp.id}.pdf'; return response
