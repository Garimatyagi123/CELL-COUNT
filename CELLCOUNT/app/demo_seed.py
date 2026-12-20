"""Create a reproducible local demo library and 12 real analysis runs.

All demo images are procedurally generated synthetic test images. Counts and
measurements are calculated by the same analysis engine used by the app.
"""
from pathlib import Path
import json
import shutil
import uuid

import cv2
import numpy as np

from . import db
from .models import ImageAsset, Experiment, AuditLog
from .analysis import analyse_image


def _make_image(path: Path, seed: int, count: int, dense: bool = False):
    rng = np.random.default_rng(seed)
    height, width = 640, 900
    yy, xx = np.mgrid[0:height, 0:width]
    image = np.clip(7 + 3*np.sin(xx/120) + 2*np.cos(yy/95), 0, 255).astype(np.uint8)
    for _ in range(count):
        cx = int(rng.integers(35, width-35)); cy = int(rng.integers(35, height-35))
        rx = int(rng.integers(11, 25)); ry = int(rng.integers(12, 27))
        angle = float(rng.integers(0, 180))
        cv2.ellipse(image, (cx, cy), (rx+5, ry+5), angle, 0, 360, 65, -1, cv2.LINE_AA)
        cv2.ellipse(image, (cx, cy), (rx, ry), angle, 0, 360, int(rng.integers(125, 205)), -1, cv2.LINE_AA)
        cv2.ellipse(image, (cx, cy), (max(4, rx//3), max(4, ry//3)), angle, 0, 360, int(rng.integers(205, 250)), -1, cv2.LINE_AA)
    if dense:
        # Add a small group of touching objects to demonstrate segmentation limits.
        for cx, cy in [(410, 290), (440, 300), (425, 325), (455, 330)]:
            cv2.circle(image, (cx, cy), 19, 155, -1, cv2.LINE_AA)
            cv2.circle(image, (cx, cy), 7, 225, -1, cv2.LINE_AA)
    image = np.clip(image.astype(np.float32) + rng.normal(0, 5, image.shape), 0, 255).astype(np.uint8)
    image = cv2.GaussianBlur(image, (3, 3), 0.65)
    cv2.imwrite(str(path), image)


def seed_demo_data(app, owner):
    """Seed 3 synthetic images and 12 completed experiments once per database."""
    if Experiment.query.filter(Experiment.name.like('DEMO - %')).count() >= 12:
        return 0

    project_root = Path(app.root_path).parent
    sample_dir = project_root / 'sample_data'
    sample_dir.mkdir(parents=True, exist_ok=True)
    upload_dir = Path(app.config['UPLOAD_FOLDER'])
    output_dir = Path(app.config['OUTPUT_FOLDER'])

    samples = [
        ('demo_epithelial_cells.png', 'Epithelial-like synthetic field', 101, 32, False),
        ('demo_fibroblast_cells.png', 'Fibroblast-like synthetic field', 202, 27, False),
        ('demo_dense_culture.png', 'Dense synthetic culture field', 303, 42, True),
    ]
    assets = []
    for filename, label, seed, count, dense in samples:
        source = sample_dir / filename
        if not source.exists():
            _make_image(source, seed, count, dense)
        stored = f'demo_{uuid.uuid4().hex}.png'
        target = upload_dir / stored
        shutil.copy2(source, target)
        image = cv2.imread(str(target), cv2.IMREAD_GRAYSCALE)
        asset = ImageAsset(
            owner_id=owner.id, filename=filename, stored_name=stored,
            title=f'DEMO - {label}',
            description='Synthetic microscopy-style image generated for software testing. Not a biological specimen.',
            width=int(image.shape[1]), height=int(image.shape[0]), channels=1,
            bit_depth=8, file_size=target.stat().st_size
        )
        db.session.add(asset); db.session.flush(); assets.append(asset)

    settings = [
        ('otsu', 0, 12, 100000, 1),
        ('otsu', 0, 25, 100000, 3),
        ('otsu', 0, 45, 100000, 5),
        ('global', 105, 20, 100000, 3),
        ('global', 135, 20, 100000, 3),
        ('global', 165, 30, 100000, 3),
        ('adaptive', 31, 15, 100000, 3),
        ('adaptive', 51, 25, 100000, 3),
        ('adaptive', 71, 35, 100000, 5),
        ('otsu', 0, 18, 900, 3),
        ('otsu', 0, 18, 1600, 3),
        ('global', 145, 18, 1600, 5),
    ]
    names = [
        'Baseline Otsu segmentation', 'Otsu with moderate smoothing', 'Otsu with stronger smoothing',
        'Global threshold - low cutoff', 'Global threshold - medium cutoff', 'Global threshold - high cutoff',
        'Adaptive Gaussian - small neighbourhood', 'Adaptive Gaussian - medium neighbourhood',
        'Adaptive Gaussian - large neighbourhood', 'Small-object filtering', 'Stricter object-area filtering',
        'Dense-field threshold comparison'
    ]
    created = 0
    for index, (method, threshold, min_area, max_area, blur) in enumerate(settings):
        asset = assets[index % len(assets)]
        result = analyse_image(upload_dir / asset.stored_name, method, threshold, min_area, max_area, blur)
        token = uuid.uuid4().hex
        folder = output_dir / token; folder.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(folder / 'mask.png'), result['mask'])
        cv2.imwrite(str(folder / 'annotated.png'), result['annotated'])
        cv2.imwrite(str(folder / 'overlay.png'), result['overlay'])
        exp = Experiment(
            user_id=owner.id, image_id=asset.id, name=f'DEMO - {index+1:02d} {names[index]}',
            method=method, threshold=threshold, min_area=min_area, max_area=max_area,
            object_count=result['count'], rejected_count=result['rejected'],
            mean_area=result['mean_area'], execution_ms=result['execution_ms'],
            result_json=json.dumps({'objects': result['objects'], 'histogram': result['histogram'], 'output_token': token}),
            notes='Preloaded software-validation experiment. The input is synthetic; detected objects are algorithm outputs, not verified biological cells.'
        )
        db.session.add(exp); created += 1
    db.session.add(AuditLog(user_id=owner.id, action='demo_library_seeded', detail=f'Created {len(assets)} synthetic images and {created} analysis experiments.'))
    db.session.commit()
    return created
