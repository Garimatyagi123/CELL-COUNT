# CellCount – Microscopy Image Analysis and Object Quantification

**CellCount** is a Python-based image-processing application designed to detect, count and quantify objects in microscopy-style images. It uses classical computer vision techniques to process images and extract useful measurements through an interactive web interface.

## Key Features

- **Image Upload:** Upload microscopy-style images for analysis.
- **Image Preprocessing:** Apply image thresholding and morphological operations to improve object detection.
- **Object Detection:** Identify individual objects using connected-component analysis.
- **Automated Counting:** Calculate the number of detected objects in an image.
- **Quantitative Measurements:** Extract object area, perimeter and position.
- **Visual Analysis:** Display processed images and detected object regions.
- **Result Management:** Store analysis records and access previous results.

## Technology Stack

- **Language:** Python
- **Backend:** Flask
- **Database:** SQLite, Flask-SQLAlchemy
- **Image Processing:** OpenCV, Pillow
- **Numerical Computing:** NumPy
- **Frontend:** HTML, CSS, JavaScript, Bootstrap

## Project Structure

The application source code and supporting files are organised inside the `CELL-COUNT/` directory.

```text
CellCount/
├── CELL-COUNT/
│   ├── app.py
│   ├── run.py
│   ├── requirements.txt
│   ├── templates/
│   └── static/
└── README.md
```
## Image Processing Approach

CellCount uses classical computer vision techniques:

1. Image preprocessing to prepare the input image.
2. Thresholding to distinguish objects from the background.
3. Morphological operations to refine detected regions.
4. Connected-component analysis to identify individual objects.
5. Extraction of measurements such as count, area, perimeter and position.

## Scientific Scope and Limitations

CellCount is an image-processing prototype that uses classical computer vision rather than a trained deep-learning model.

Its demonstration images are synthetic microscopy-style examples. Detection accuracy and measurement reliability need to be evaluated using real microscopy datasets with manually annotated reference results before biological or scientific conclusions can be drawn.

## Future Scope

- Testing with experimentally acquired microscopy images.
- Improving segmentation under varying illumination and image quality.
- Comparing automated counts against manually annotated datasets.
- Exploring machine-learning-based object detection methods.

---

**Developed by:** Garima Tyagi  
**Project:** CellCount – Microscopy Image Analysis and Object Quantification
