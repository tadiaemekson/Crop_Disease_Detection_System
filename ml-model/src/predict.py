import os
import argparse
import json
import torch
import numpy as np
from PIL import Image
from torchvision import transforms
from model import CropDiseaseCNN, get_mobilenet_v3

# ImageNet statistics for normalization
IMAGENET_MEAN = [0.485, 0.456, 0.406]
IMAGENET_STD = [0.229, 0.224, 0.225]

def parse_args():
    parser = argparse.ArgumentParser(description="Predict Crop Disease from Image")
    parser.add_argument("--image", type=str, required=True, help="Path to input image")
    parser.add_argument("--model_path", type=str, required=True, help="Path to saved model weights (.pth) or ONNX model (.onnx)")
    parser.add_argument("--classes_json", type=str, default="ml-model/models/classes.json", help="Path to classes.json file")
    parser.add_argument("--model_type", type=str, default="mobilenet", choices=["cnn", "mobilenet"], help="Model architecture type (only for .pth files)")
    parser.add_argument("--img_size", type=int, default=224, help="Input image size")
    return parser.parse_args()

def preprocess_image(image_path, img_size=224):
    """
    Loads and preprocesses an image for inference.
    """
    image = Image.open(image_path).convert("RGB")
    
    # Define validation transforms
    val_transform = transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD)
    ])
    
    # Apply transform and add batch dimension
    img_tensor = val_transform(image).unsqueeze(0)
    return img_tensor, image

def predict_pytorch(img_tensor, model_path, num_classes, model_type):
    """
    Runs inference using a PyTorch model.
    """
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    # Load model architecture
    if model_type == "cnn":
        model = CropDiseaseCNN(num_classes=num_classes)
    else:
        model = get_mobilenet_v3(num_classes=num_classes, pretrained=False)
        
    # Load model weights
    model.load_state_dict(torch.load(model_path, map_location=device))
    model.to(device)
    model.eval()
    
    with torch.no_grad():
        outputs = model(img_tensor.to(device))
        probabilities = torch.softmax(outputs, dim=1)[0]
        
    return probabilities.cpu().numpy()

def predict_onnx(img_tensor, onnx_path):
    """
    Runs inference using an ONNX model via ONNX Runtime.
    """
    import onnxruntime as ort
    
    # Convert image tensor to numpy array
    img_numpy = img_tensor.numpy()
    
    # Load ONNX session
    session = ort.InferenceSession(onnx_path)
    
    # Get input and output names
    input_name = session.get_inputs()[0].name
    output_name = session.get_outputs()[0].name
    
    # Run inference
    raw_outputs = session.run([output_name], {input_name: img_numpy})[0]
    
    # Apply softmax on logits to get probabilities
    logits = raw_outputs[0]
    exp_logits = np.exp(logits - np.max(logits))  # stable softmax
    probabilities = exp_logits / np.sum(exp_logits)
    
    return probabilities

def main():
    args = parse_args()
    
    # Load class names
    if not os.path.exists(args.classes_json):
        raise FileNotFoundError(f"Classes mapping file not found at {args.classes_json}. Run training first.")
    with open(args.classes_json, "r") as f:
        class_names = json.load(f)
        
    num_classes = len(class_names)
    
    # Preprocess image
    img_tensor, _ = preprocess_image(args.image, args.img_size)
    
    # Detect file type
    is_onnx = args.model_path.endswith(".onnx")
    
    if is_onnx:
        print("Running ONNX inference session...")
        try:
            probabilities = predict_onnx(img_tensor, args.model_path)
        except Exception as e:
            print(f"Error during ONNX inference: {e}")
            return
    else:
        print("Running PyTorch inference session...")
        try:
            probabilities = predict_pytorch(img_tensor, args.model_path, num_classes, args.model_type)
        except Exception as e:
            print(f"Error during PyTorch inference: {e}")
            return
            
    # Get top prediction
    predicted_idx = int(np.argmax(probabilities))
    confidence = float(probabilities[predicted_idx])
    predicted_class = class_names[predicted_idx]
    
    # Sort all classes by confidence descending
    predictions = []
    for idx, prob in enumerate(probabilities):
        predictions.append({
            "class": class_names[idx],
            "confidence": float(prob)
        })
    predictions = sorted(predictions, key=lambda x: x["confidence"], reverse=True)
    
    # Print results in clean JSON format
    result = {
        "status": "success",
        "prediction": predicted_class,
        "confidence": confidence,
        "class_index": predicted_idx,
        "all_predictions": predictions[:5]  # Top 5 predictions
    }
    
    print("\n=== PREDICTION RESULT ===")
    print(json.dumps(result, indent=2))
    
if __name__ == "__main__":
    main()
