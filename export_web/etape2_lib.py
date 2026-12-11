from common import *
import onnx, onnxruntime as ort, os, json
from onnxruntime.quantization import quantize_static, QuantFormat, QuantType, CalibrationDataReader
from onnxruntime.quantization.shape_inference import quant_pre_process
from onnxconverter_common import float16
X = np.load(EXP / "X_test.npy"); L = np.load(EXP / "L_torch_test.npy"); df = lire("test")
Pt = softmax(L); off = json.load(open(PROJET / "reports/test_resnet18_finetune.json"))
class R(CalibrationDataReader):
    def __init__(s):
        tr = lire("train"); idx = np.random.RandomState(0).choice(len(tr), 200, replace=False)
        s.it = iter([{"image": tenseur_png(tr.p224.iloc[i])[None]} for i in idx])
    def get_next(s): return next(s.it, None)
def evalue(path):
    s = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    Lo = np.concatenate([s.run(["logits"], {"image": X[i:i+1]})[0] for i in range(len(X))])
    Po = softmax(Lo); pred = Po.argmax(1); m = metriques(df.label.values, pred)
    r = dict(taille_mo=os.path.getsize(path)/1e6, meme_classe=float((pred == Pt.argmax(1)).mean()), ecart_proba=float(np.abs(Po - Pt).mean()),
             d_sens=abs(m["sens"]-off["sensibilite"]), d_spec=abs(m["spec"]-off["specificite"]), d_f1=abs(m["macro_f1"]-off["macro_f1"]))
    r["ok"] = r["meme_classe"] >= .995 and r["ecart_proba"] < .01 and max(r["d_sens"], r["d_spec"], r["d_f1"]) < .005
    return r
