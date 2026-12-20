import cv2, numpy as np, time, json
from skimage.measure import regionprops

def analyse_image(path, method='otsu', threshold=0, min_area=20, max_area=100000, blur=3, watershed=False):
    start=time.perf_counter()
    image=cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    if image is None: raise ValueError('Image could not be decoded.')
    if image.ndim==3:
        if image.shape[2]==4: image=cv2.cvtColor(image,cv2.COLOR_BGRA2GRAY)
        else: image=cv2.cvtColor(image,cv2.COLOR_BGR2GRAY)
    if image.ndim!=2: raise ValueError('Only 2D grayscale or RGB images are supported in this version.')
    if image.dtype!=np.uint8:
        lo,hi=np.percentile(image,[1,99]); image=np.clip((image.astype(np.float32)-lo)*255/max(hi-lo,1),0,255).astype('uint8')
    k=max(1,int(blur)); k=k if k%2 else k+1
    smooth=cv2.GaussianBlur(image,(k,k),0) if k>1 else image
    if method=='otsu':
        _,mask=cv2.threshold(smooth,0,255,cv2.THRESH_BINARY+cv2.THRESH_OTSU)
        # Microscopy samples often have bright cells on dark background; choose polarity with fewer foreground pixels.
        if np.mean(mask)>127: mask=cv2.bitwise_not(mask)
        used_threshold=0
    elif method=='adaptive':
        block=max(3,int(threshold)//2*2+1)
        mask=cv2.adaptiveThreshold(smooth,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY,block,2)
        if np.mean(mask)>127: mask=cv2.bitwise_not(mask)
        used_threshold=block
    else:
        used_threshold=int(np.clip(threshold,0,255))
        _,mask=cv2.threshold(smooth,used_threshold,255,cv2.THRESH_BINARY)
        if np.mean(mask)>127: mask=cv2.bitwise_not(mask)
    mask=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    labels_n, labels, stats, centroids=cv2.connectedComponentsWithStats(mask,8)
    accepted=[]; rejected=0; annotated=cv2.cvtColor(image,cv2.COLOR_GRAY2BGR)
    areas=[]
    for i in range(1,labels_n):
        x,y,w,h,area=stats[i]
        if area<min_area or area>max_area: rejected+=1; continue
        obj=(labels==i).astype('uint8')
        contours,_=cv2.findContours(obj,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
        perimeter=float(cv2.arcLength(contours[0],True)) if contours else 0.0
        circularity=float(4*np.pi*area/(perimeter*perimeter)) if perimeter else 0.0
        cx,cy=centroids[i]
        item={'id':len(accepted)+1,'area_px':int(area),'perimeter_px':round(perimeter,2),'equivalent_diameter_px':round(float(np.sqrt(4*area/np.pi)),2),'centroid_x':round(float(cx),2),'centroid_y':round(float(cy),2),'bbox_width_px':int(w),'bbox_height_px':int(h),'circularity':round(circularity,3),'aspect_ratio':round(float(w/max(h,1)),3)}
        accepted.append(item); areas.append(area)
        cv2.drawContours(annotated,contours,-1,(70,230,210),1)
        cv2.putText(annotated,str(item['id']),(int(cx),int(cy)),cv2.FONT_HERSHEY_SIMPLEX,.38,(255,80,220),1,cv2.LINE_AA)
    overlay=cv2.addWeighted(cv2.cvtColor(image,cv2.COLOR_GRAY2BGR),.72,annotated,.28,0)
    elapsed=(time.perf_counter()-start)*1000
    return {'width':int(image.shape[1]),'height':int(image.shape[0]),'method':method,'threshold_used':used_threshold,'count':len(accepted),'rejected':rejected,'mean_area':round(float(np.mean(areas)),2) if areas else 0,'execution_ms':round(elapsed,2),'objects':accepted,'mask':mask,'annotated':annotated,'overlay':overlay,'histogram':np.histogram(image,bins=32,range=(0,256))[0].tolist()}
