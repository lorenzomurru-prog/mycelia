"""Esporta il modello B3 con due uscite: impronta (1536 numeri, prima dell'ultimo strato) e logit."""
import sys, torch, timm
src, dst = sys.argv[1], sys.argv[2]
m = timm.create_model("tf_efficientnet_b3.ap_in1k", pretrained=False, num_classes=2829)
m.load_state_dict(torch.load(src, map_location="cpu", weights_only=True), strict=True); m.eval()
class Due(torch.nn.Module):
    def __init__(s, m): super().__init__(); s.m = m
    def forward(s, x):
        f = s.m.forward_head(s.m.forward_features(x), pre_logits=True)
        return f, s.m.get_classifier()(f)
x = torch.randn(2, 3, 384, 384)
torch.onnx.export(Due(m), x, dst, input_names=["immagine"], output_names=["impronta", "logit"], opset_version=17,
                  dynamic_axes={"immagine": {0: "n"}, "impronta": {0: "n"}, "logit": {0: "n"}})
import onnxruntime as ort, numpy as np, time
s = ort.InferenceSession(dst, providers=["CPUExecutionProvider"])
f, l = s.run(None, {"immagine": x.numpy()})
print("impronta", f.shape, "diff logit", float(np.abs(l - m(x).detach().numpy()).max()))
xb = np.random.randn(16, 3, 384, 384).astype(np.float32)
t = time.time(); s.run(None, {"immagine": xb}); print("16 immagini in %.1fs" % (time.time() - t))
torch.save({"w": m.get_classifier().weight.detach(), "b": m.get_classifier().bias.detach()}, dst.replace(".onnx", "-testa.pt"))
