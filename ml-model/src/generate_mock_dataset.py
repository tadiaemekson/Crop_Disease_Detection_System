import os
import numpy as np
from PIL import Image

def generate_mock_image(file_path, size=(224, 224)):
    """Generates a random colored image and saves it to file_path."""
    # Create random RGB array
    arr = np.random.randint(0, 256, (size[1], size[0], 3), dtype=np.uint8)
    img = Image.fromarray(arr)
    img.save(file_path)

def main():
    base_dir = "ml-model/mock_dataset/raw"
    classes = [
        "Tomato___healthy",
        "Tomato___Tomato_yellow_leaf_curl_virus",
        "Apple___healthy",
        "Apple___Apple_scab"
    ]
    
    images_per_class = 20
    
    print(f"Generating mock dataset in '{base_dir}'...")
    
    for class_name in classes:
        class_dir = os.path.join(base_dir, class_name)
        os.makedirs(class_dir, exist_ok=True)
        
        for i in range(images_per_class):
            img_name = f"img_{i}.jpg"
            img_path = os.path.join(class_dir, img_name)
            generate_mock_image(img_path)
                
    print("Mock dataset generation completed successfully!")
    print(f"Structure:")
    print(f" - {base_dir}: {len(classes)} classes, {images_per_class} images/class")

if __name__ == "__main__":
    main()
