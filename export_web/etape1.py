from common import *
import onnx, onnxruntime as ort
m = charger_modele(); w = Wrapper(m).eval()
df = lire("test")
X = np.stack([tenseur_png(p) for p in df.p224]); np.save(EXP / "X_test.npy", X)
with torch.no_grad():
    L = np.concatenate([m(torch.from_numpy(X[i:i+64])).numpy() for i in range(0, len(X), 64)])
np.save(EXP / "L_torch_test.npy", L)
P = softmax(L); pred = P.argmax(1)
print("metriques torch", metriques(df.label.values, pred))
print("avec seuil: pas applique (metriques JSON sur classe argmax)")
dummy = torch.zeros(1, 3, 224, 224)
torch.onnx.export(w, dummy, str(EXP / "fp32.onnx"), input_names=["image"], output_names=["logits", "cartes"], opset_version=17, dynamo=False)
mo = onnx.load(str(EXP / "fp32.onnx")); onnx.checker.check_model(mo)
print([ (i.name, [d.dim_value for d in i.type.tensor_type.shape.dim]) for i in list(mo.graph.input)+list(mo.graph.output)], mo.opset_import)
s = ort.InferenceSession(str(EXP / "fp32.onnx"), providers=["CPUExecutionProvider"])
Lo = np.concatenate([s.run(["logits"], {"image": X[i:i+1]})[0] for i in range(0, 200)])
print("max diff logits (200)", np.abs(Lo - L[:200]).max())
