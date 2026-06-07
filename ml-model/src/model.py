import torch
import torch.nn as nn
import torchvision.models as models

class CropDiseaseCNN(nn.Module):
    """
    A simple custom CNN architecture for crop disease classification.
    Suitable for fast training from scratch on small datasets.
    """
    def __init__(self, num_classes):
        super(CropDiseaseCNN, self).__init__()
        self.features = nn.Sequential(
            # Conv block 1
            nn.Conv2d(3, 32, kernel_size=3, padding=1),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2, 2), # 112x112
            
            # Conv block 2
            nn.Conv2d(32, 64, kernel_size=3, padding=1),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2, 2), # 56x56
            
            # Conv block 3
            nn.Conv2d(64, 128, kernel_size=3, padding=1),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2, 2), # 28x28
            
            # Conv block 4
            nn.Conv2d(128, 256, kernel_size=3, padding=1),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(2, 2)  # 14x14
        )
        
        self.avgpool = nn.AdaptiveAvgPool2d((1, 1))
        
        self.classifier = nn.Sequential(
            nn.Linear(256, 128),
            nn.ReLU(inplace=True),
            nn.Dropout(0.5),
            nn.Linear(128, num_classes)
        )
        
    def forward(self, x):
        x = self.features(x)
        x = self.avgpool(x)
        x = torch.flatten(x, 1)
        x = self.classifier(x)
        return x

def get_mobilenet_v3(num_classes, pretrained=True, freeze_features=False):
    """
    Returns a MobileNetV3-Large model configured for crop disease classification.
    Uses transfer learning.
    """
    # Load pre-trained weights if requested
    if pretrained:
        weights = models.MobileNet_V3_Large_Weights.DEFAULT
        model = models.mobilenet_v3_large(weights=weights)
    else:
        model = models.mobilenet_v3_large()
        
    # Optionally freeze all features parameters
    if freeze_features:
        for param in model.features.parameters():
            param.requires_grad = False
            
    # Replace classifier head
    # Original classifier has: Linear(960, 1280) -> Hardswish -> Dropout -> Linear(1280, 1000)
    in_features = model.classifier[0].in_features
    
    # We replace the entire classifier with a new one
    model.classifier = nn.Sequential(
        nn.Linear(in_features, 512),
        nn.Hardswish(inplace=True),
        nn.Dropout(p=0.2, inplace=True),
        nn.Linear(512, num_classes)
    )
    
    return model

if __name__ == "__main__":
    # Test architectures
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Testing models on {device}")
    
    dummy_input = torch.randn(2, 3, 224, 224).to(device)
    
    cnn = CropDiseaseCNN(num_classes=38).to(device)
    out_cnn = cnn(dummy_input)
    print(f"Custom CNN Output Shape: {out_cnn.shape}")
    
    mobilenet = get_mobilenet_v3(num_classes=38, pretrained=False).to(device)
    out_mb = mobilenet(dummy_input)
    print(f"MobileNetV3 Output Shape: {out_mb.shape}")
