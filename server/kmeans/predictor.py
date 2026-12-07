import cv2
import numpy as np
from pathlib import Path
import joblib

VERSION = 'multiescala_v2'
SIZE = 256
Y, X = np.indices((SIZE, SIZE))
RAD = np.minimum((np.hypot(Y-128, X-128)/np.hypot(128,128)*32).astype(int),31).ravel()
RAD_N = np.maximum(np.bincount(RAD,minlength=32),1)

def resize(img):
    return cv2.resize(img,(SIZE,SIZE), interpolation=cv2.INTER_AREA if max(img.shape[:2])>=SIZE else cv2.INTER_CUBIC)

def stats(a):
    return np.array([a.mean(),a.std(),*np.percentile(a,[10,50,90,99])],dtype=np.float32)

def vista(img):
    img=resize(img)
    g=cv2.cvtColor(img,cv2.COLOR_BGR2GRAY).astype(np.float32)/255
    f=np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(g)))).astype(np.float32)
    radial=np.bincount(RAD,weights=f.ravel(),minlength=32)/RAD_N
    radial2=np.bincount(RAD,weights=f.ravel()**2,minlength=32)/RAD_N
    partes=[cv2.resize(f,(16,16),interpolation=cv2.INTER_AREA).ravel(),radial,np.sqrt(np.maximum(radial2-radial**2,0))]
    for k in (3,5,7):
        r=np.abs(g-cv2.GaussianBlur(g,(k,k),0))
        partes.extend([cv2.resize(r,(8,8),interpolation=cv2.INTER_AREA).ravel(),stats(r)])
    c=g[1:-1,1:-1]; lbp=np.zeros(c.shape,np.uint8)
    for i,(dy,dx) in enumerate([(0,0),(0,1),(0,2),(1,2),(2,2),(2,1),(2,0),(1,0)]):
        lbp |= ((g[dy:dy+c.shape[0],dx:dx+c.shape[1]]>=c).astype(np.uint8)<<i)
    partes.append(np.bincount(lbp.ravel(),minlength=256)/lbp.size)
    d=np.log1p(np.abs(cv2.dct(g)))
    partes.append(cv2.resize(d,(16,16),interpolation=cv2.INTER_AREA).ravel())
    hsv=cv2.cvtColor(img,cv2.COLOR_BGR2HSV).astype(np.float32)/np.array([179,255,255],np.float32)
    partes.extend([stats(hsv[:,:,i]) for i in range(3)])
    return np.concatenate(partes).astype(np.float32)

def extraer(img):
    h,w=img.shape[:2]; lado=min(h,w,SIZE)
    posiciones=[(0,0),(0,w-lado),(h-lado,0),(h-lado,w-lado),((h-lado)//2,(w-lado)//2)]
    # Evita recalcular recortes idénticos en imágenes pequeñas, conservando sus pesos.
    cache={}
    for y,x in posiciones:
        if (y,x) not in cache: cache[y,x]=vista(img[y:y+lado,x:x+lado])
    locales=np.stack([cache[pos] for pos in posiciones])
    return np.concatenate([vista(img),locales.mean(0),locales.std(0)]).astype(np.float32)

def extraer_ruta(ruta):
    img=cv2.imread(str(ruta),cv2.IMREAD_COLOR)
    return None if img is None else extraer(img)

def normalizar(X):
    return X/np.maximum(np.linalg.norm(X,axis=1,keepdims=True),1e-8)

def distancias(X,C):
    return np.maximum((X*X).sum(1,keepdims=True)+(C*C).sum(1)-2*X@C.T,0)

def puntuacion(X,C,tasas,esferico,vecinos,temperatura):
    X=normalizar(X) if esferico else X
    D=distancias(X,C)
    ids=np.argsort(D,axis=1)[:,:min(vecinos,len(C))]
    d=np.take_along_axis(D,ids,axis=1)
    pesos=np.exp(-(d-d[:,0:1])/max(float(temperatura),1e-8))
    return (pesos*tasas[ids]).sum(1)/pesos.sum(1)

class KMeansDetector:
    def __init__(self,directorio_modelo='.'):
        base=Path(directorio_modelo)
        self.prep=joblib.load(base/'preprocesador_final.joblib')
        with np.load(base/'modelo_kmeans_final.npz',allow_pickle=False) as datos:
            self.m={k:datos[k] for k in datos.files}
        if str(self.m['version'])!=VERSION: raise ValueError('Versión incompatible')
    def predecir(self,ruta_imagen):
        img=cv2.imread(str(ruta_imagen),cv2.IMREAD_COLOR)
        if img is None: raise ValueError('Imagen ilegible')
        x=self.prep['pca'].transform(self.prep['scaler'].transform(extraer(img)[None,:]))[:,:int(self.m['componentes'])].astype(np.float32)
        s=float(puntuacion(x,self.m['centroides'],self.m['tasas'],bool(self.m['esferico']),int(self.m['vecinos']),float(self.m['temperatura']))[0])
        u=float(self.m['umbral'])
        return {'prediccion':'FAKE' if s>=u else 'REAL','puntuacion_ia':s,'umbral':u,'cerca_del_umbral':abs(s-u)<0.05,'resolucion_original':(img.shape[1],img.shape[0])}
