from pathlib import Path
import numpy as np
import cv2, joblib
from scipy.spatial.distance import cdist
from sklearn.preprocessing import normalize
from . import dbscan_features as core

def espacio(X,d,l2):
    Z=np.ascontiguousarray(X[:,:d]); return normalize(Z) if l2 else Z

def evidencia(X,C,L,cy,tasas,eps,k=15):
    # Vecinos núcleo más cercanos; bloques para limitar RAM.
    k=min(k,len(C)); assert k>0
    global_s=[]; local_s=[]; nearest=[]; grupos=[]
    for i in range(0,len(X),128):
        D=cdist(X[i:i+128],C,'sqeuclidean')
        ids=np.argpartition(D,k-1,axis=1)[:,:k]
        dist=np.take_along_axis(D,ids,axis=1)
        orden=np.argsort(dist,axis=1); ids=np.take_along_axis(ids,orden,axis=1); dist=np.take_along_axis(dist,orden,axis=1)
        g=L[ids[:,0]]; r=np.sqrt(dist[:,0])/eps
        # Voto local suave de etiquetas de entrenamiento, no del test.
        pesos=np.exp(-(dist-dist[:,0:1])/max(eps**2*.25,1e-12))
        votos=(pesos*cy[ids]).sum(1)/pesos.sum(1)
        global_s.append(tasas[g]); local_s.append(votos); nearest.append(r); grupos.append(g)
    return tuple(np.concatenate(a) for a in (global_s,local_s,nearest,grupos))

def aplicar(ev,modo,radio):
    global_s,local_s,r,g=ev
    s=global_s.copy() if modo=='estricto' else (0.25*global_s+0.75*local_s)
    s[r>radio]=np.nan
    return s,np.where(r<=radio,g,-1)

class DBSCANDetector:
    def __init__(self, directorio_modelo=None):
        base=Path(directorio_modelo) if directorio_modelo else Path(__file__).resolve().parent
        self.prep=joblib.load(base/'preprocesador.joblib')
        self.modelos={}
        for modo in ('estricto','hibrido'):
            with np.load(base/f'modelo_{modo}.npz',allow_pickle=False) as f:
                a={k:f[k] for k in f.files}
            if str(a['version'])!=core.VERSION or str(a['version_db'])!='dbscan_v2' or str(a['modo'])!=modo:
                raise ValueError('Modelo incompatible: '+modo)
            self.modelos[modo]=a
    def predecir(self,ruta_imagen):
        img=cv2.imread(str(ruta_imagen),cv2.IMREAD_COLOR)
        if img is None: raise ValueError('Imagen ilegible')
        x=self.prep['pca'].transform(self.prep['scaler'].transform(core.extraer(img)[None,:])).astype(np.float32)
        resultado={}
        for modo,a in self.modelos.items():
            Z=espacio(x,int(a['d']),bool(a['l2']))
            ev=evidencia(Z,a['C'],a['L'],a['cy'],a['tasas'],float(a['eps']),int(a['k']))
            s,g=aplicar(ev,modo,float(a['radio'])); u=float(a['umbral']); v=float(s[0]); r=float(ev[2][0])
            resultado[modo]={'prediccion': 'INDETERMINADO' if not np.isfinite(v) else ('FAKE' if v>=u else 'REAL'), 'puntuacion_ia':v if np.isfinite(v) else None,'umbral':u,'cluster':int(g[0]),'distancia_eps':r,'fuera_de_eps':r>1}
        return resultado

if __name__=='__main__':
    import argparse,json
    parser=argparse.ArgumentParser(); parser.add_argument('imagen'); args=parser.parse_args()
    print(json.dumps(DBSCANDetector().predecir(args.imagen),ensure_ascii=False,indent=2,allow_nan=False))
