# Rapport d'export web (ResNet18 fine-tuné)

Source : models/resNet18_finetune.pt. Métriques PyTorch recalculées sur le test (1384 images) : identiques au JSON officiel (VP 1089, FN 72, VN 223, FP 0, sensibilité 0,93798, spécificité 1,0, macro-F1 0,92320).

## Variantes (entrée = PNG 224, 1384 images du test)
| Variante | Taille | Même classe | Écart moyen proba | Δ sens | Δ spéc | Δ macro-F1 | Verdict |
|---|---|---|---|---|---|---|---|
| fp32 | 44,70 Mo | 100 % | 2e-7 | 0 | 0 | 0 | OK |
| int8 QDQ per-channel | 11,30 Mo | 96,60 % | 0,0171 | 0,0172 | 0,0090 | 0,0207 | échec |
| int8 QDQ per-tensor | 11,23 Mo | 67,70 % | 0,164 | 0,308 | 0 | 0,340 | échec |
| fp16 (IO fp32) | 22,36 Mo | 100 % | 9,6e-5 | 0 | 0 | 0 | OK |

Int8 : quantize_static, QDQ, calibration sur 200 images du train (graine 0), après quant_pre_process.

## Version retenue : fp16 (22,36 Mo)
La plus petite à passer tous les critères. Opérateurs : Add, Cast, Conv, Flatten, Gemm, GlobalAveragePool, MaxPool, Relu (rien d'exotique). Correctif appliqué : convert_float_to_float16 laissait GlobalAveragePool branché sur la sortie fp32 `cartes` (modèle invalide) ; le branchement a été redirigé vers le tenseur fp16 interne. Écart max logits ONNX fp16 vs PyTorch sur les 22 références : 0,055. Export : opset 17, batch 1, noms image / logits / cartes ; onnx.checker OK.
Point à vérifier côté navigateur : onnxruntime-web wasm doit charger un Conv fp16 (ORT insère normalement des Cast vers fp32). Si échec, repli : export_web/fp32.onnx (44,7 Mo).

## Galerie et références
12 images du test (graine 0) : 8 fortes confiances (2 par classe), 1 sous le seuil (conf 0,74), 3 échecs (tumeurs prédites notumor, conf >= 0,997). Marge ONNX vs seuil >= 0,01 et même classe que PyTorch. tests/irm_reference.json : 22 entrées (12 galerie, 10 brutes : 512x512 L et RGB, notumor de petite taille, plusieurs tailles, RGB). Positions : 20 indices plats, tous dans le canal 0 (donc valables aussi pour le gris 224), dont le centre.

## Licence du dataset
Kaggle masoudnickparvar/brain-tumor-mri-dataset (Masoud Nickparvar, version 2) : Attribution 4.0 International (CC BY 4.0). Redistribution autorisée avec attribution. À afficher : "Brain Tumor MRI Dataset, Masoud Nickparvar, Kaggle, CC BY 4.0 (https://www.kaggle.com/datasets/masoudnickparvar/brain-tumor-mri-dataset). Agrège figshare (brain tumor dataset), SARTAJ et Br35H ; images recadrées/redimensionnées (224x224, gris)." Mentionner la modification des images.
