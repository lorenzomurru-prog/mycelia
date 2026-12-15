"""Converte un modello BVRA (timm) in ONNX per il browser."""
import sys, torch, timm
src, dst = sys.argv[1], sys.argv[2]
arch = sys.argv[3] if len(sys.argv) > 3 else "tf_efficientnet_b0.ap_in1k"
ncl = int(sys.argv[4]) if len(sys.argv) > 4 else 1604
lato = int(sys.argv[5]) if len(sys.argv) > 5 else 299
m = timm.create_model(arch, pretrained=False, num_classes=ncl)
sd = torch.load(src, map_location="cpu", weights_only=True)
print(m.load_state_dict(sd, strict=True))
m.eval()
x = torch.randn(1, 3, lato, lato)
torch.onnx.export(m, x, dst, input_names=["immagine"], output_names=["logit"],
                  opset_version=17, dynamic_axes={"immagine": {0: "n"}, "logit": {0: "n"}})
import onnx, onnxruntime as ort, numpy as np
onnx.checker.check_model(onnx.load(dst))
s = ort.InferenceSession(dst, providers=["CPUExecutionProvider"])
a = s.run(None, {"immagine": x.numpy()})[0]
b = m(x).detach().numpy()
print("differenza massima torch/onnx:", float(np.abs(a - b).max()))
print("config:", m.pretrained_cfg.get("mean"), m.pretrained_cfg.get("std"))
