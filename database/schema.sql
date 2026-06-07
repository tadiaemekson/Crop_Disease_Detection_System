-- ====================================================================
-- Database Schema for Crop Disease Detection System (MySQL / MariaDB)
-- Compatible with WAMP stack
-- ====================================================================

-- 1. Users Table
-- Stores user accounts for saving history and personalized recommendations.
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 2. Treatments Table
-- Stores descriptions, remedies, and controls for each crop disease class.
CREATE TABLE IF NOT EXISTS treatments (
    id INT AUTO_INCREMENT PRIMARY KEY,
    disease_name VARCHAR(150) UNIQUE NOT NULL,
    description TEXT NOT NULL,
    chemical_control TEXT NOT NULL,
    organic_control TEXT NOT NULL,
    preventive_measures TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_treatments_disease (disease_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 3. Scans Table
-- Stores logs of crop leaf disease detections.
CREATE TABLE IF NOT EXISTS scans (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NULL,
    image_url VARCHAR(500) NOT NULL,
    crop_type VARCHAR(100) NOT NULL,
    disease_name VARCHAR(150) NOT NULL,
    confidence FLOAT NOT NULL,
    scanned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    FOREIGN KEY (disease_name) REFERENCES treatments(disease_name) ON DELETE RESTRICT,
    INDEX idx_scans_user_id (user_id),
    INDEX idx_scans_disease_name (disease_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- ====================================================================
-- Prepopulated Crop Disease Treatments and Descriptions
-- Matches the current classes predicted by the CNN model
-- ====================================================================

INSERT IGNORE INTO treatments (disease_name, description, chemical_control, organic_control, preventive_measures)
VALUES 
(
    'Apple___Apple_scab',
    'Apple scab is a serious disease of apple trees caused by the ascomycete fungus Venturia inaequalis. It causes brown or olive-colored lesions on leaves and scab-like spots on fruit.',
    'Apply protective fungicides such as Captan, Mancozeb, or Myclobutanil during early green tip stage through petal fall. Rotate fungicide classes to prevent resistance.',
    'Apply liquid sulfur, copper octanoate, or neem oil during the growing season. Spraying compost tea can also help establish beneficial microbes on the foliage.',
    'Rake and destroy fallen leaves and fruit in autumn to reduce overwintering spores. Prune branches during dormancy to improve air circulation and sunlight penetration.'
),
(
    'Tomato___Tomato_yellow_leaf_curl_virus',
    'Tomato yellow leaf curl virus (TYLCV) is a destructive plant virus transmitted by the silverleaf whitefly (Bemisia tabaci). Symptoms include severe leaf curling, yellowing, and stunted growth, leading to massive yield loss.',
    'Apply systemic insecticides targeting whiteflies (e.g., Imidacloprid, Acetamiprid, or Pyrethroids). Note that spraying insecticides is only secondary to vector exclusion.',
    'Use organic neem oil, insecticidal soap, or horticultural oils to suppress whitefly populations. Introduce natural predators such as ladybugs, lacewings, and predatory mites.',
    'Install fine-mesh insect-proof netting in greenhouses. Use reflective silver mulches to deter whiteflies. Immediately pull up and bag infected plants to prevent further spread.'
),
(
    'Apple___healthy',
    'Healthy apple tree foliage showing no signs of fungal, bacterial, or viral infection.',
    'No chemical controls are needed. Avoid unnecessary chemical applications to preserve the tree\'s natural microbiome.',
    'No organic treatments are needed. Focus on nourishing the soil with organic compost.',
    'Maintain regular watering schedules, provide balanced fertilization based on soil tests, and monitor foliage regularly for early signs of pests or disease.'
),
(
    'Tomato___healthy',
    'Healthy tomato foliage showing no signs of viral, bacterial, or fungal infection.',
    'No chemical controls are needed.',
    'No organic treatments are needed.',
    'Provide adequate spacing between tomato plants, stake/cage plants off the ground to improve airflow, water at the soil level to keep foliage dry, and rotate crops annually.'
);