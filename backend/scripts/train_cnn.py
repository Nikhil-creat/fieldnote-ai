"""Fine-tune the HVAC defect CNN. Usage: python scripts/train_cnn.py DATA_DIR [epochs]
DATA_DIR must hold one folder per class, named exactly as in app.vision.CLASSES."""
import sys
sys.path.insert(0, ".")
import torch, torchvision as tv
from torch.utils.data import DataLoader
from app.config import S
from app.vision import CLASSES

def main(root, epochs=5):
    T = tv.transforms
    tf = T.Compose([T.Resize((224, 224)), T.RandomHorizontalFlip(), T.ColorJitter(.2, .2), T.ToTensor(), T.Normalize([.485, .456, .406], [.229, .224, .225])])
    ds = tv.datasets.ImageFolder(root, transform=tf)
    assert ds.classes == CLASSES, f"folders must be exactly {CLASSES}"
    m = getattr(tv.models, S.cnn_arch)(weights="DEFAULT")
    m.fc = torch.nn.Linear(m.fc.in_features, len(CLASSES))
    opt = torch.optim.Adam(m.parameters(), lr=1e-4)
    dev = "cuda" if torch.cuda.is_available() else "cpu"; m.to(dev).train()
    for ep in range(epochs):
        tot = ok = 0
        for x, y in DataLoader(ds, batch_size=32, shuffle=True, num_workers=2):
            x, y = x.to(dev), y.to(dev); out = m(x); loss = torch.nn.functional.cross_entropy(out, y)
            opt.zero_grad(); loss.backward(); opt.step()
            tot += len(y); ok += int((out.argmax(1) == y).sum())
        print(f"epoch {ep + 1}: train acc {ok / tot:.3f}")
    S.data_dir.mkdir(parents=True, exist_ok=True)
    torch.save(m.cpu().state_dict(), S.data_dir / "hvac_cnn.pt"); print("saved", S.data_dir / "hvac_cnn.pt")

if __name__ == "__main__": main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 5)
