import os
import torch
from torch.utils.data import DataLoader, random_split
from torchvision import datasets, transforms

# ImageNet statistics for normalization
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

class TransformedSubset(torch.utils.data.Dataset):
    """
    A custom wrapper around Subset to apply different transforms
    to training and validation sets.
    """
    def __init__(self, subset, transform=None):
        self.subset = subset
        self.transform = transform
        
    def __getitem__(self, index):
        x, y = self.subset[index]
        if self.transform:
            x = self.transform(x)
        return x, y
        
    def __len__(self):
        return len(self.subset)

def get_transforms(img_size=224):
    """
    Returns train and validation/test data transforms.
    """
    train_transform = transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomVerticalFlip(),
        transforms.RandomRotation(20),
        transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2, hue=0.1),
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD)
    ])
    
    val_transform = transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD)
    ])
    
    return train_transform, val_transform

def get_dataloaders(data_dir, batch_size=32, val_split=0.2, num_workers=2, img_size=224, seed=42):
    """
    Loads dataset from data_dir and returns train_loader, val_loader, and class_names.
    """
    # Check if directory exists
    if not os.path.exists(data_dir):
        raise FileNotFoundError(f"Data directory {data_dir} does not exist.")
        
    train_transform, val_transform = get_transforms(img_size)
    
    # We use a custom dataset wrapper to apply different transforms to train and validation sets
    full_dataset = datasets.ImageFolder(root=data_dir)
    class_names = full_dataset.classes
    
    # Calculate lengths
    val_len = int(len(full_dataset) * val_split)
    train_len = len(full_dataset) - val_len
    
    # Split dataset
    generator = torch.Generator().manual_seed(seed)
    train_subset, val_subset = random_split(full_dataset, [train_len, val_len], generator=generator)
    
    train_dataset = TransformedSubset(train_subset, train_transform)
    val_dataset = TransformedSubset(val_subset, val_transform)
    
    # Create dataloaders
    train_loader = DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=True,
        num_workers=num_workers,
        pin_memory=True
    )
    
    val_loader = DataLoader(
        val_dataset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=num_workers,
        pin_memory=True
    )
    
    return train_loader, val_loader, class_names
