# CELLCOUNT — Microscopy Image Analysis & Quantification

CELLCOUNT is a Flask-based microscopy image-analysis workspace. It includes image upload, preprocessing, threshold segmentation, connected-component object detection, per-object measurements, experiment history, PDF reports and a four-role permission system.

## Important scientific scope

The current release implements **classical image processing**, not a trained biological cell-recognition model. Detected objects are candidates and must not automatically be interpreted as cells. Validate segmentation manually against ground truth before using results in research. Measurements are in pixels because physical calibration metadata is not yet implemented. The included sample image is synthetic and intended only for software testing.

## Requirements

- Windows 10/11
- Python 3.11 recommended
- VS Code (optional)

## Windows installation

Open PowerShell in the extracted `CELLCOUNT` folder:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and replace `SECRET_KEY` with a long random value. Then create the first Administrator:

```powershell
flask --app run.py create-admin
```

Start the application:

```powershell
python run.py
```

Open http://127.0.0.1:5000

## Roles

- **Administrator**: full platform administration; create multiple administrator accounts, manage users and roles, and view audit events.
- **Dataset Admin**: access shared image library and analyse accessible images.
- **Researcher**: upload images, analyse and manage own experiments.
- **Student**: upload images, analyse and manage own experiments.

Public registration creates Student accounts. Never expose demo accounts or development credentials on a public deployment.


## Local demonstration accounts

For local evaluation only, run `python seed_demo_accounts.py` after installing dependencies and configuring `.env`. The script asks you to set separate passwords interactively for the four demo accounts; use unique passwords of at least 12 characters. Do not reuse these passwords elsewhere or use demo accounts on a public deployment.

## Workflow

1. Register or sign in.
2. Upload a PNG, JPG or TIFF image.
3. Choose Otsu, global or adaptive thresholding.
4. Set minimum and maximum object area and blur kernel.
5. Run detection. CELLCOUNT saves the mask, overlay, annotated image and measurements.
6. Open the experiment and download its PDF report.

## Supported image formats and limits

PNG, JPG/JPEG and TIFF. The current web workflow supports 2D grayscale or RGB images, with a 25 MB upload limit and 40 megapixel dimension limit. For multipage TIFF, the current implementation reads the first page only. OME-TIFF, Bio-Formats, true multichannel channel controls, 3D stacks, Cellpose and U-Net are not included in this release.

## Preloaded demonstration library

After creating the first Administrator, CELLCOUNT automatically creates a shared demo library containing three generated microscopy-style images and runs 12 completed analyses with different segmentation methods and parameter settings. These appear in the Image Library, Dashboard and Experiments page for every signed-in role. Users can open the demo experiments, inspect the calculated object measurements, view annotated outputs and download PDF reports. They can also upload their own images and create additional experiments.

For an existing database that already has a Administrator, run `flask --app run.py seed-demo-data` once to load the demo library. The command is idempotent and will not duplicate a complete set.

All preloaded images are synthetic software-test images, not real biological specimens. The 12 experiment outputs are genuinely calculated by CELLCOUNT's classical image-processing pipeline at seed time; they are not hand-written counts or validated ground-truth cell counts. Detected objects must not automatically be interpreted as biological cells.

## Security and deployment notes

- Passwords are hashed using Werkzeug.
- CSRF protection is enabled.
- Uploaded files are checked by Pillow and stored under generated names.
- User ownership is checked on image and experiment routes.
- Use PostgreSQL, HTTPS, a production WSGI server, persistent private storage, backups, secure secrets and rate limiting before public deployment. The included development server is not for production.
- Administrators can view all user experiments; other roles see their own experiments.

## Tests

Run:

```powershell
python -m pytest
```

The initial test suite checks the segmentation engine on generated synthetic inputs. Add deployment-specific integration and permission tests before production use.


## Four-role account structure

CELLCOUNT uses exactly four roles: **Administrator**, **Dataset Administrator**, **Researcher**, and **Student**. There is no Superadmin role. Administrator is the highest-privilege role and can create multiple Administrator accounts, manage users, review audit activity, and manage platform operations.

For local demonstration accounts, run `python seed_demo_accounts.py`. The script does not store passwords in the source code or repository. The script also converts legacy `superadmin` records from an earlier package to the `admin` role. Do not use these demo credentials on a public deployment.
