# Train the CNN, split by patient_id
import json
from pathlib import Path

import pandas as pd
import torch
from PIL import Image
from sklearn.metrics import balanced_accuracy_score
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms

IMG_DIR = Path("data/images")
CLASSES = ["ACK", "BCC", "MEL", "NEV", "SCC", "SEK"]

df = pd.read_csv("data/metadata.csv")
df = df[df.img_id.apply(lambda n: (IMG_DIR / n).exists())]
print("Images found:", len(df))
if df.empty:
    raise SystemExit("No images in data/images")

split = json.loads(Path("models/split.json").read_text())
train_df = df[df.patient_id.isin(split["train"])]
val_df = df[df.patient_id.isin(split["val"])]

normalize = transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
train_tf = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.RandomHorizontalFlip(),
    transforms.RandomVerticalFlip(),
    transforms.ToTensor(), normalize,
])
val_tf = transforms.Compose([
    transforms.Resize((224, 224)), transforms.ToTensor(), normalize,
])

class SkinData(Dataset):
    def __init__(self, frame, tf):
        self.frame, self.tf = frame.reset_index(drop=True), tf

    def __len__(self):
        return len(self.frame)

    def __getitem__(self, i):
        row = self.frame.iloc[i]
        image = Image.open(IMG_DIR / row.img_id).convert("RGB")
        return self.tf(image), CLASSES.index(row.diagnostic)

train_dl = DataLoader(SkinData(train_df, train_tf), batch_size=16, shuffle=True)
val_dl = DataLoader(SkinData(val_df, val_tf), batch_size=16)

device = "cuda" if torch.cuda.is_available() else "cpu"
model = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
model.fc = nn.Linear(model.fc.in_features, len(CLASSES))
model.to(device)

# Rare conditions get a higher weight
counts = train_df.diagnostic.value_counts().reindex(CLASSES, fill_value=0).clip(lower=1)
weights = torch.tensor((len(train_df) / counts).values, dtype=torch.float32)
loss_fn = nn.CrossEntropyLoss(weight=weights.to(device))
optimizer = torch.optim.Adam(model.parameters(), lr=1e-4)

best = 0
Path("models").mkdir(exist_ok=True)
for epoch in range(8):
    model.train()
    for x, y in train_dl:
        optimizer.zero_grad()
        loss_fn(model(x.to(device)), y.to(device)).backward()
        optimizer.step()

    model.eval()
    truth, preds = [], []
    with torch.no_grad():
        for x, y in val_dl:
            preds += model(x.to(device)).argmax(1).cpu().tolist()
            truth += y.tolist()

    score = balanced_accuracy_score(truth, preds)
    print(f"Epoch {epoch + 1}: balanced accuracy {score:.3f}")
    if score > best:
        best = score
        torch.save(model.state_dict(), "models/image_model.pt")

print("Best:", round(best, 3))