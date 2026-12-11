from etape2_lib import *
import onnx
m = onnx.load(str(EXP / "fp32.onnx"))
del m.graph.value_info[:]
m16 = float16.convert_float_to_float16(m, keep_io_types=True, disable_shape_infer=True)
for n in m16.graph.node:
    if n.op_type == 'GlobalAveragePool' and n.input[0] == 'cartes':
        n.input[0] = '/layer4/layer4.1/relu_1/Relu_cast_to_cartes'
onnx.checker.check_model(m16)
onnx.save(m16, str(EXP / "fp16.onnx"))
try:
    r = evalue(EXP / "fp16.onnx")
except Exception as e:
    r = {"erreur": str(e)[:400]}
print(r)
res = json.load(open(EXP / "resultats_variantes.json")); res["fp16"] = r
json.dump(res, open(EXP / "resultats_variantes.json", "w"), indent=1)
