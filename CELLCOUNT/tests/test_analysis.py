import numpy as np, cv2
from app.analysis import analyse_image

def test_analysis_counts_separated_blobs(tmp_path):
    im=np.zeros((160,200),dtype=np.uint8)
    cv2.circle(im,(40,40),10,220,-1); cv2.circle(im,(100,80),14,220,-1); cv2.circle(im,(160,120),8,220,-1)
    p=tmp_path/'test.png'; cv2.imwrite(str(p),im)
    result=analyse_image(p,method='otsu',min_area=20,max_area=2000,blur=1)
    assert result['count']==3
    assert len(result['objects'])==3
