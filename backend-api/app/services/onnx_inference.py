import os
import json
import numpy as np
from PIL import Image
import onnxruntime as ort

# ImageNet normalization statistics
IMAGENET_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
IMAGENET_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)

class ONNXInferenceService:
    def __init__(self, model_path: str, classes_path: str):
        self.model_path = model_path
        self.classes_path = classes_path
        self.session = None
        self.classes = []
        self.input_name = None
        self.output_name = None
        self.is_loaded = False
        
    def load_model(self):
        """Loads the ONNX model session and class names."""
        if self.is_loaded:
            return
            
        if not os.path.exists(self.model_path):
            raise FileNotFoundError(f"ONNX Model file not found at {self.model_path}")
            
        if not os.path.exists(self.classes_path):
            raise FileNotFoundError(f"Classes mapping file not found at {self.classes_path}")
            
        # Load classes JSON
        with open(self.classes_path, "r") as f:
            self.classes = json.load(f)
            
        # Load ONNX Inference Session
        # We specify CPU provider for lightness and portability
        self.session = ort.InferenceSession(self.model_path, providers=["CPUExecutionProvider"])
        self.input_name = self.session.get_inputs()[0].name
        self.output_name = self.session.get_outputs()[0].name
        self.is_loaded = True
        print(f"ONNX Inference Service loaded successfully. Model: {self.model_path}, Classes count: {len(self.classes)}")
        
    def preprocess(self, image_bytes: bytes, img_size: int = 224) -> np.ndarray:
        """
        Preprocesses raw image bytes into the format required by the model:
        - Resizes to (img_size, img_size)
        - Normalizes pixel values using ImageNet mean/std
        - Reorders layout from HWC to CHW
        - Adds batch dimension
        """
        from io import BytesIO
        image = Image.open(BytesIO(image_bytes)).convert("RGB")
        image = image.resize((img_size, img_size))
        
        # Convert to numpy array and scale to [0, 1]
        img_arr = np.array(image, dtype=np.float32) / 255.0
        
        # Normalize
        img_arr = (img_arr - IMAGENET_MEAN) / IMAGENET_STD
        
        # Reorder dimensions from HWC to CHW
        img_arr = np.transpose(img_arr, (2, 0, 1))
        
        # Add batch dimension
        img_arr = np.expand_dims(img_arr, axis=0)
        return img_arr

    def predict(self, image_bytes: bytes) -> dict:
        """
        Runs prediction on raw image bytes.
        """
        if not self.is_loaded:
            self.load_model()
            
        # Preprocess
        input_data = self.preprocess(image_bytes)
        
        # Run ONNX inference
        outputs = self.session.run([self.output_name], {self.input_name: input_data})[0]
        logits = outputs[0]
        
        # Apply stable softmax
        exp_logits = np.exp(logits - np.max(logits))
        probabilities = exp_logits / np.sum(exp_logits)
        
        # Sort predictions
        predictions = []
        for idx, prob in enumerate(probabilities):
            predictions.append({
                "class": self.classes[idx],
                "confidence": float(prob)
            })
            
        predictions = sorted(predictions, key=lambda x: x["confidence"], reverse=True)
        top_prediction = predictions[0]
        
        return {
            "prediction": top_prediction["class"],
            "confidence": top_prediction["confidence"],
            "all_predictions": predictions[:5]  # Top 5 predictions
        }
