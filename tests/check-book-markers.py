"""Score the native purple, white-numbered holster mesh in the fixed book fixture."""
import sys
import cv2
import numpy as np

def numbered_bubbles(image):
    hsv=cv2.cvtColor(image,cv2.COLOR_BGR2HSV)
    purple=cv2.inRange(hsv,np.uint8((130,56,37)),np.uint8((174,240,220)))
    _,_,components,_=cv2.connectedComponentsWithStats(purple)
    matches=[]
    for x,y,w,h,area in components[1:]:
        if area < 120 or not .45 < w/h < 2.25 or area < .22*w*h:
            continue
        region=hsv[y:y+h,x:x+w]
        white=((region[:,:,1]<60)&(region[:,:,2]>170)).sum()
        if white >= max(10,.02*w*h):
            matches.append((int(x),int(y),int(w),int(h)))
    return matches

if __name__ == "__main__":
    failed=False
    for path in sys.argv[1:]:
        image=cv2.imread(path)
        if image is None or image.std()<8:
            raise SystemExit("Missing or blank eye image: "+path)
        boxes=numbered_bubbles(image)
        print(f"{path}: {len(boxes)} numbered purple holster markers {boxes}")
        failed |= bool(boxes)
    sys.exit(int(failed))
