# Heatmap showing which skin area mattered
import sys
import threading

import cv2
import numpy as np
import torch
from PIL import Image
from torch import nn
from torchvision import models, transforms

from app.config import IMAGE_MODEL_PATH

CLASSES = ["ACK", "BCC", "MEL", "NEV", "SCC", "SEK"]

model = models.resnet18()
model.fc = nn.Linear(model.fc.in_features, len(CLASSES))
model.load_state_dict(
    torch.load(IMAGE_MODEL_PATH, map_location="cpu", weights_only=True)
)
model.eval()

_lock = threading.Lock()
features = {}
model.layer4.register_forward_hook(lambda m, i, out: features.update(maps=out))

tf = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
])

def explain_image(path, out_path="models/heatmap.png"):
    image = Image.open(path).convert("RGB")
    with _lock:
        features.clear()
        scores = model(tf(image).unsqueeze(0))
        probs = scores.softmax(1)[0]
        best = int(probs.argmax())

        maps = features["maps"]
        grads = torch.autograd.grad(scores[0, best], maps)[0]
        weights = grads.mean(dim=(2, 3), keepdim=True)
        cam = torch.relu((weights * maps).sum(1))[0].detach().numpy()
        probs_out = {c: round(float(p), 3) for c, p in zip(CLASSES, probs.detach())}
    cam = cam / (cam.max() + 1e-8)

    photo = np.array(image.resize((224, 224)))
    heat = cv2.applyColorMap(np.uint8(255 * cv2.resize(cam, (224, 224))), cv2.COLORMAP_JET)
    heat = cv2.cvtColor(heat, cv2.COLOR_BGR2RGB)
    Image.fromarray(np.uint8(0.6 * photo + 0.4 * heat)).save(out_path)

    return {
        "prediction": CLASSES[best],
        "probabilities": probs_out,
        "heatmap": out_path,
    }

if __name__ == "__main__":
    print(explain_image(sys.argv[1]))