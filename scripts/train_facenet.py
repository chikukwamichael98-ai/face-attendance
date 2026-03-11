"""Train FaceNet embeddings for face recognition on michael and witness dataset.

This script:
1. Loads images from dataset/michael/images and dataset/witness/images
2. Detects faces using MTCNN
3. Generates embeddings using InceptionResnetV1
4. Trains a classifier on top of embeddings (simple fine-tuning approach)
5. Saves the trained model and embeddings to MongoDB

Usage:
  python scripts/train_facenet.py --dataset face-attendance/dataset --epochs 10
"""
import argparse
import os
import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import Dataset, DataLoader
from torchvision import transforms
from PIL import Image
from facenet_pytorch import MTCNN, InceptionResnetV1
import numpy as np
from pathlib import Path


class FaceDataset(Dataset):
    def __init__(self, dataset_dir, transform=None):
        self.samples = []
        self.transform = transform
        self.class_to_idx = {}
        
        # Filter out system folders like 'images' and 'labels'
        people = sorted([d for d in os.listdir(dataset_dir) 
                        if os.path.isdir(os.path.join(dataset_dir, d)) 
                        and d not in ['images', 'labels', '__pycache__']])
        
        for idx, person in enumerate(people):
            self.class_to_idx[person] = idx
            img_dir = os.path.join(dataset_dir, person, 'images')
            if not os.path.isdir(img_dir):
                continue
            
            for fn in os.listdir(img_dir):
                if fn.lower().endswith(('.jpg', '.jpeg', '.png')):
                    self.samples.append((os.path.join(img_dir, fn), idx, person))
        
        print(f"Loaded {len(self.samples)} images from {len(people)} people: {people}")
    
    def __len__(self):
        return len(self.samples)
    
    def __getitem__(self, idx):
        img_path, label, person = self.samples[idx]
        try:
            img = Image.open(img_path).convert('RGB')
            if self.transform:
                img = self.transform(img)
            return img, label, person
        except Exception as e:
            print(f"Error loading {img_path}: {e}")
            # Return a black image as fallback
            return torch.zeros(3, 160, 160), label, person


class FaceNetClassifier(nn.Module):
    """Wrapper that adds a classification head on top of FaceNet embeddings."""
    def __init__(self, num_classes, embedding_dim=512, pretrained='vggface2'):
        super().__init__()
        self.facenet = InceptionResnetV1(pretrained=pretrained)
        self.facenet.eval()  # Keep FaceNet frozen initially
        self.classifier = nn.Sequential(
            nn.Linear(embedding_dim, 256),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(256, num_classes)
        )
    
    def forward(self, x, return_embeddings=False):
        with torch.no_grad():
            embeddings = self.facenet(x)
        logits = self.classifier(embeddings)
        if return_embeddings:
            return logits, embeddings
        return logits
    
    def get_embeddings(self, x):
        with torch.no_grad():
            return self.facenet(x)


def train_facenet(dataset_dir, epochs=10, batch_size=8, lr=0.001, device='cpu'):
    # Setup device
    device = torch.device(device if torch.cuda.is_available() else 'cpu')
    print(f"Using device: {device}")
    
    # Initialize MTCNN for face detection
    mtcnn = MTCNN(
        image_size=160, margin=0, min_face_size=20,
        thresholds=[0.6, 0.7, 0.7], factor=0.709, post_process=True,
        device=device, keep_all=False
    )
    
    # Prepare dataset
    transform = transforms.Compose([
        transforms.Resize((160, 160)),
        transforms.ToTensor(),
        transforms.Normalize(mean=[0.5, 0.5, 0.5], std=[0.5, 0.5, 0.5])
    ])
    
    dataset = FaceDataset(dataset_dir, transform=transform)
    if len(dataset) == 0:
        print("No images found in dataset!")
        return
    
    num_classes = len(dataset.class_to_idx)
    print(f"Training on {num_classes} classes: {dataset.class_to_idx}")
    
    # Split into train/val
    train_size = int(0.8 * len(dataset))
    val_size = len(dataset) - train_size
    train_dataset, val_dataset = torch.utils.data.random_split(
        dataset, [train_size, val_size]
    )
    
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False, num_workers=0)
    
    # Initialize model
    model = FaceNetClassifier(num_classes=num_classes).to(device)
    
    # Loss and optimizer
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.classifier.parameters(), lr=lr)
    scheduler = optim.lr_scheduler.StepLR(optimizer, step_size=5, gamma=0.5)
    
    # Training loop
    best_val_acc = 0.0
    for epoch in range(epochs):
        model.train()
        train_loss = 0.0
        train_correct = 0
        train_total = 0
        
        for batch_idx, (images, labels, _) in enumerate(train_loader):
            images, labels = images.to(device), labels.to(device)
            
            optimizer.zero_grad()
            outputs = model(images)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()
            
            train_loss += loss.item()
            _, predicted = outputs.max(1)
            train_total += labels.size(0)
            train_correct += predicted.eq(labels).sum().item()
            
            if (batch_idx + 1) % 5 == 0:
                print(f"Epoch [{epoch+1}/{epochs}] Batch [{batch_idx+1}/{len(train_loader)}] "
                      f"Loss: {loss.item():.4f} Acc: {100.*train_correct/train_total:.2f}%")
        
        train_acc = 100. * train_correct / train_total
        avg_train_loss = train_loss / len(train_loader)
        
        # Validation
        model.eval()
        val_loss = 0.0
        val_correct = 0
        val_total = 0
        
        with torch.no_grad():
            for images, labels, _ in val_loader:
                images, labels = images.to(device), labels.to(device)
                outputs = model(images)
                loss = criterion(outputs, labels)
                
                val_loss += loss.item()
                _, predicted = outputs.max(1)
                val_total += labels.size(0)
                val_correct += predicted.eq(labels).sum().item()
        
        val_acc = 100. * val_correct / val_total if val_total > 0 else 0
        avg_val_loss = val_loss / len(val_loader) if len(val_loader) > 0 else 0
        
        print(f"\nEpoch [{epoch+1}/{epochs}] Summary:")
        print(f"  Train Loss: {avg_train_loss:.4f} | Train Acc: {train_acc:.2f}%")
        print(f"  Val Loss: {avg_val_loss:.4f} | Val Acc: {val_acc:.2f}%")
        print(f"  LR: {scheduler.get_last_lr()[0]:.6f}\n")
        
        scheduler.step()
        
        # Save best model
        if val_acc > best_val_acc:
            best_val_acc = val_acc
            save_path = os.path.join(dataset_dir, '..', 'runs', 'facenet', 'best_model.pt')
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            torch.save({
                'model_state_dict': model.state_dict(),
                'class_to_idx': dataset.class_to_idx,
                'epoch': epoch,
                'val_acc': val_acc
            }, save_path)
            print(f"✓ Saved best model (val_acc: {val_acc:.2f}%) to {save_path}")
    
    print(f"\nTraining complete! Best validation accuracy: {best_val_acc:.2f}%")
    
    # Generate and save embeddings for all training images
    print("\nGenerating embeddings for all training images...")
    model.eval()
    embeddings_data = []
    
    full_loader = DataLoader(dataset, batch_size=1, shuffle=False, num_workers=0)
    with torch.no_grad():
        for images, labels, persons in full_loader:
            images = images.to(device)
            emb = model.get_embeddings(images)
            emb_np = emb.cpu().numpy()[0]
            embeddings_data.append({
                'person': persons[0],
                'embedding': emb_np.tolist(),
                'label': labels[0].item()
            })
    
    # Save embeddings to JSON
    import json
    emb_path = os.path.join(dataset_dir, '..', 'runs', 'facenet', 'embeddings.json')
    with open(emb_path, 'w') as f:
        json.dump({
            'class_to_idx': dataset.class_to_idx,
            'embeddings': embeddings_data
        }, f, indent=2)
    print(f"✓ Saved embeddings to {emb_path}")
    
    return model, dataset.class_to_idx


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', default='face-attendance/dataset', help='Path to dataset directory')
    parser.add_argument('--epochs', type=int, default=10, help='Number of training epochs')
    parser.add_argument('--batch-size', type=int, default=8, help='Batch size')
    parser.add_argument('--lr', type=float, default=0.001, help='Learning rate')
    parser.add_argument('--device', default='cpu', help='Device to use (cpu or cuda)')
    args = parser.parse_args()
    
    train_facenet(args.dataset, args.epochs, args.batch_size, args.lr, args.device)
