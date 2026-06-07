import os
import argparse
import json
import torch
import torch.nn as nn
import torch.optim as optim
from torch.optim.lr_scheduler import CosineAnnealingLR
# matplotlib is optional and only imported if available for plotting
from dataset import get_dataloaders
from model import CropDiseaseCNN, get_mobilenet_v3

def parse_args():
    parser = argparse.ArgumentParser(description="Train Crop Disease Detection Model")
    parser.add_argument("--data_dir", type=str, required=True, help="Path to dataset root folder")
    parser.add_argument("--model_type", type=str, default="mobilenet", choices=["cnn", "mobilenet"], help="Model type")
    parser.add_argument("--epochs", type=int, default=15, help="Number of training epochs")
    parser.add_argument("--batch_size", type=int, default=32, help="Batch size for training")
    parser.add_argument("--lr", type=float, default=1e-3, help="Learning rate")
    parser.add_argument("--val_split", type=float, default=0.2, help="Validation split ratio")
    parser.add_argument("--save_dir", type=str, default="ml-model/models", help="Directory to save checkpoints")
    parser.add_argument("--img_size", type=int, default=224, help="Input image size")
    return parser.parse_args()

def plot_history(history, save_path):
    """
    Plots training and validation loss/accuracy.
    """
    try:
        import matplotlib.pyplot as plt
        epochs = range(1, len(history["train_loss"]) + 1)
        
        plt.figure(figsize=(12, 5))
        
        # Loss plot
        plt.subplot(1, 2, 1)
        plt.plot(epochs, history["train_loss"], "b-", label="Train Loss")
        plt.plot(epochs, history["val_loss"], "r-", label="Val Loss")
        plt.title("Training and Validation Loss")
        plt.xlabel("Epochs")
        plt.ylabel("Loss")
        plt.legend()
        plt.grid(True)
        
        # Accuracy plot
        plt.subplot(1, 2, 2)
        plt.plot(epochs, history["train_acc"], "b-", label="Train Acc")
        plt.plot(epochs, history["val_acc"], "r-", label="Val Acc")
        plt.title("Training and Validation Accuracy")
        plt.xlabel("Epochs")
        plt.ylabel("Accuracy")
        plt.legend()
        plt.grid(True)
        
        plt.tight_layout()
        plt.savefig(save_path)
        plt.close()
        print(f"Training metrics plot saved to {save_path}")
    except ImportError:
        print("matplotlib not installed, skipping plotting. History saved as JSON.")

def export_onnx(model, save_path, img_size=224, device="cpu"):
    """
    Exports a PyTorch model to ONNX format.
    """
    model.eval()
    dummy_input = torch.randn(1, 3, img_size, img_size, device=device)
    try:
        torch.onnx.export(
            model,
            dummy_input,
            save_path,
            export_params=True,
            opset_version=11,
            do_constant_folding=True,
            input_names=["input"],
            output_names=["output"],
            dynamic_axes={"input": {0: "batch_size"}, "output": {0: "batch_size"}}
        )
        print(f"Successfully exported model to ONNX format at {save_path}")
    except Exception as e:
        print(f"Failed to export model to ONNX format: {e}")

def main():
    args = parse_args()
    os.makedirs(args.save_dir, exist_ok=True)
    
    # Set device
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Using device: {device}")
    
    # Get DataLoaders
    print("Loading data...")
    try:
        train_loader, val_loader, class_names = get_dataloaders(
            data_dir=args.data_dir,
            batch_size=args.batch_size,
            val_split=args.val_split,
            img_size=args.img_size
        )
    except Exception as e:
        print(f"Error loading data: {e}")
        return
        
    num_classes = len(class_names)
    print(f"Number of classes: {num_classes}")
    print(f"Class Names: {class_names}")
    
    # Save class names mapping
    classes_path = os.path.join(args.save_dir, "classes.json")
    with open(classes_path, "w") as f:
        json.dump(class_names, f, indent=4)
    print(f"Class mapping saved to {classes_path}")
    
    # Model selection
    if args.model_type == "cnn":
        print("Initializing Custom CNN model...")
        model = CropDiseaseCNN(num_classes=num_classes)
    else:
        print("Initializing MobileNetV3 Transfer Learning model...")
        # Since it's a transfer learning task, we fine-tune all weights but we could freeze if training set was small
        model = get_mobilenet_v3(num_classes=num_classes, pretrained=True)
        
    model = model.to(device)
    
    # Loss, Optimizer, Scheduler
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    scheduler = CosineAnnealingLR(optimizer, T_max=args.epochs)
    
    # History tracking
    history = {
        "train_loss": [], "train_acc": [],
        "val_loss": [], "val_acc": []
    }
    
    best_acc = 0.0
    best_model_path = os.path.join(args.save_dir, "best_model.pth")
    
    print("Starting training loop...")
    for epoch in range(args.epochs):
        model.train()
        running_loss = 0.0
        running_corrects = 0
        total_train = 0
        
        for inputs, labels in train_loader:
            inputs, labels = inputs.to(device), labels.to(device)
            
            optimizer.zero_grad()
            outputs = model(inputs)
            loss = criterion(outputs, labels)
            
            loss.backward()
            optimizer.step()
            
            # Statistics
            _, preds = torch.max(outputs, 1)
            running_loss += loss.item() * inputs.size(0)
            running_corrects += torch.sum(preds == labels.data).item()
            total_train += inputs.size(0)
            
        scheduler.step()
        
        epoch_train_loss = running_loss / total_train
        epoch_train_acc = running_corrects / total_train
        
        # Validation phase
        model.eval()
        running_val_loss = 0.0
        running_val_corrects = 0
        total_val = 0
        
        with torch.no_grad():
            for inputs, labels in val_loader:
                inputs, labels = inputs.to(device), labels.to(device)
                
                outputs = model(inputs)
                loss = criterion(outputs, labels)
                
                _, preds = torch.max(outputs, 1)
                running_val_loss += loss.item() * inputs.size(0)
                running_val_corrects += torch.sum(preds == labels.data).item()
                total_val += inputs.size(0)
                
        epoch_val_loss = running_val_loss / total_val
        epoch_val_acc = running_val_corrects / total_val
        
        # Save history
        history["train_loss"].append(epoch_train_loss)
        history["train_acc"].append(epoch_train_acc)
        history["val_loss"].append(epoch_val_loss)
        history["val_acc"].append(epoch_val_acc)
        
        print(f"Epoch {epoch+1}/{args.epochs} - "
              f"Train Loss: {epoch_train_loss:.4f} Acc: {epoch_train_acc:.4f} | "
              f"Val Loss: {epoch_val_loss:.4f} Acc: {epoch_val_acc:.4f}")
              
        # Checkpoint: Save best model
        if epoch_val_acc > best_acc:
            best_acc = epoch_val_acc
            torch.save(model.state_dict(), best_model_path)
            print(f" => Saved new best model checkpoint to {best_model_path} (Val Acc: {best_acc:.4f})")
            
    print("Training finished!")
    print(f"Best Validation Accuracy: {best_acc:.4f}")
    
    # Load best model for ONNX export
    print("Loading best model weights for export...")
    model.load_state_dict(torch.load(best_model_path))
    
    # Save training history plot
    plot_history(history, os.path.join(args.save_dir, "training_history.png"))
    
    # Save training history to JSON
    history_path = os.path.join(args.save_dir, "history.json")
    with open(history_path, "w") as f:
        json.dump(history, f, indent=4)
    print(f"Training history JSON saved to {history_path}")
    
    # Export to ONNX
    onnx_path = os.path.join(args.save_dir, "best_model.onnx")
    export_onnx(model, onnx_path, img_size=args.img_size, device=device)

if __name__ == "__main__":
    main()