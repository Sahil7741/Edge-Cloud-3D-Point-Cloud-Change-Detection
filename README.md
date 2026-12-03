# 🌐 3D Point Cloud Change Detection — Edge–Cloud Pipeline

> **B.Tech Project (BTP) | ABV-IIITM Gwalior | Department of Information Technology**
> Supervised by **Prof. Kiran Kumar Pattanaik**

[![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)](https://www.python.org/)
[![Open3D](https://img.shields.io/badge/Open3D-0.17+-green)](http://www.open3d.org/)
[![XGBoost](https://img.shields.io/badge/XGBoost-2.0+-orange)](https://xgboost.ai/)
[![License](https://img.shields.io/badge/License-MIT-lightgrey)](LICENSE)

---

## 📌 Overview

This project presents an **end-to-end Edge–Cloud integrated pipeline** for **bitemporal 3D point cloud change detection** — automatically identifying what changed between two 3D LiDAR scans of the same urban scene (new buildings, demolitions, vegetation changes, etc.).

Training runs on cloud (Kaggle), while the lightweight inference model is deployed directly on a **Raspberry Pi 4B** — enabling low-cost, on-site field analysis without cloud dependency.

> 📄 **Research paper accepted at ANTIC International Conference** — proceedings to be published by **Springer**.

---

## 🏗️ Pipeline Architecture

![Full pipeline: from LiDAR device to Raspberry Pi inference output](assets/pipeline/BTP.png)

The complete end-to-end flow — from a handheld LiDAR device capturing `.ply` files, through cloud-based preprocessing and model training, to on-device inference on a Raspberry Pi 4B producing a color-coded output point cloud.

---

## 📂 Repository Structure

```
3D-Point-Cloud/
│
├── 📓 beetp.ipynb                  # Main pipeline notebook (preprocessing → training)
├── 📓 point-cloud-2.ipynb          # Extended experiments and model comparison
│
├── 📁 edge_inference/
│   └── infer_xgboost.py            # Raspberry Pi 4B edge inference & resource profiler
│
├── 📁 assets/
│   ├── 📁 pipeline/
│   │   ├── BTP.png                 # Full system architecture diagram
│   │   ├── flowchart.png           # Detailed step-by-step flowchart
│   │   └── architecture.png        # Edge hardware resource comparison chart
│   └── 📁 results/
│       ├── metrics.jpg             # Model accuracy/F1/precision/recall table
│       ├── random_forest.jpg       # Random Forest confusion matrix
│       ├── knn.jpg                 # KNN confusion matrix
│       ├── logistic_regression.jpg # Logistic Regression confusion matrix
│       └── xgboost.jpg             # XGBoost confusion matrix
│
├── 📁 docs/
│   ├── protocol.py                 # TCP/UDP sync protocol (compression, checksums, diffs)
│   ├── receiver.py                 # GUI receiver with real-time notepad sync
│   └── deep_learning_models_explored.txt  # Notes on DL alternatives
│
├── 📁 outputs/
│   ├── inferred_labels.txt         # Per-point binary predictions (0=unchanged, 1=changed)
│   └── sample_output.ply           # Color-coded point cloud visualizing detected changes
│
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 📊 Results

### Model Performance Metrics

![Model comparison: Accuracy, Precision, Recall, F1-Score across all 4 models](assets/results/metrics.jpg)

| Model | Accuracy | Precision | Recall | F1-Score |
|-------|----------|-----------|--------|----------|
| Random Forest | 0.75 | 0.85 | 0.75 | 0.79 |
| Logistic Regression | 0.40 | 0.42 | 0.40 | 0.40 |
| K-Nearest Neighbors | **0.90** | **0.86** | **0.90** | **0.87** |
| **XGBoost** ✅ | **0.90** | **0.86** | **0.90** | **0.88** |

### Edge Hardware Resource Usage (Raspberry Pi 4B)

![RAM, CPU, and Inference Time comparison across models on Raspberry Pi 4B](assets/pipeline/architecture.png)

| Model | Model Size | RAM Usage | Inference Time (Pi 4B) | Edge Deployable |
|-------|-----------|-----------|------------------------|----------------|
| Random Forest | **1642.27 MB** | 139.66 MB | 183.6 s | ❌ Too large |
| K-Nearest Neighbors | 46.36 MB | 113.30 MB | 127.5 s | ⚠️ Borderline |
| **XGBoost** | **2.24 MB** | **33.42 MB** | **121.3 s** | ✅ **Selected** |
| Logistic Regression | 0.01 MB | 74.88 MB | 122.5 s | ✅ Fast, low accuracy |

> **Key insight:** XGBoost and KNN both achieve 90% accuracy / 0.88 F1. XGBoost was selected for Raspberry Pi 4B deployment because its **2.24 MB model size** (~733x smaller than Random Forest) and **33.42 MB RAM footprint** fit comfortably within edge constraints while achieving the fastest inference (121.3 s).

> 🎥 **Live Edge Demo Video:** [Watch on YouTube](https://youtu.be/FS80BiFMFN8)

### Per-Model Confusion Matrices

| KNN | Logistic Regression |
|-----|-------------------|
| ![KNN confusion matrix](assets/results/knn.jpg) | ![Logistic Regression confusion matrix](assets/results/logistic_regression.jpg) |

| Random Forest | XGBoost |
|--------------|---------|
| ![Random Forest confusion matrix](assets/results/random_forest.jpg) | ![XGBoost confusion matrix](assets/results/xgboost.jpg) |

---

## 🔬 Technical Details

### Dataset
**Urb3DCD: Urban Point Clouds Simulated Dataset for 3D Change Detection**
- Source: [Kaggle – `urd3dcd/IEEE_Dataset_V2_Lid05_MS`](https://www.kaggle.com/datasets)
- Format: `.ply` files (non-standard `params` element — required custom parsing)
- Scenes: 10+ urban Lyon scenes (LyonN1–LyonN14), each with ~150K–170K points
- Per-point attributes: `x, y, z, R, G, B, label_ch, label_mono`

### Preprocessing Steps

| Step | Method | Purpose |
|------|--------|---------|
| **Custom PLY Parsing** | `plyfile` library | Handle non-standard `params` element (Open3D incompatible) |
| **Statistical Outlier Removal** | `k=20, std_ratio=2.0` | Remove sensor noise |
| **Voxel Downsampling** | `voxel_size=0.05m` | Reduce point density while preserving geometry |
| **ICP Registration** | Point-to-point ICP | Align epoch0 and epoch1 for accurate comparison |

### Feature Engineering

Three hand-crafted features per point:

| Feature | What It Detects |
|---------|----------------|
| **C2C Distance** — min Euclidean dist to nearest point in epoch1 | Geometric displacement (new structures) |
| **Nearest Neighbor Distance** — min dist to nearest point in same cloud | Local density changes |
| **Color Difference** — RGB Euclidean distance between epochs | Appearance changes (paint, vegetation) |

### Pipeline Flowchart

![Step-by-step pipeline flowchart](assets/pipeline/flowchart.png)

---

## 🚀 Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/Sahil7741/Edge-Cloud-3D-Point-Cloud-Change-Detection.git
cd Edge-Cloud-3D-Point-Cloud-Change-Detection
pip install -r requirements.txt
```

### 2. Download Dataset

Download the Urb3DCD dataset from Kaggle:
```bash
kaggle datasets download -d <dataset-id>
```

### 3. Run the Pipeline

Open and run `beetp.ipynb` on Kaggle (recommended for GPU/RAM) or locally:
```bash
jupyter notebook beetp.ipynb
```

### 4. Raspberry Pi Edge Inference & Profiling

Run the standalone edge inference script (which profiles RAM, CPU, and stage-by-stage latency via `psutil` and exports `inferred_labels.txt` + color-coded `output_colored.ply`):
```bash
python edge_inference/infer_xgboost.py
```

---

## 🧠 Deep Learning Alternatives Explored

Four Siamese-architecture deep learning models were studied (see `docs/deep_learning_models_explored.txt`) but not deployed — computationally prohibitive for edge devices:

| Model | Architecture |
|-------|-------------|
| **SimaPointNet++** | Siamese PointNet++ with hierarchical feature extraction |
| **SiamGCN** | Siamese Graph Convolutional Network |
| **SiameseKPConv** | Siamese Kernel Point Convolution |
| **F2S3** | Feature-to-Segment Siamese Network |

---

## 👥 Team

| Name | Roll No. |
|------|----------|
| Kusuma Rushikesh | 2022IMT-065 |
| Narsingoji Vamshidhar | 2022IMT-077 |
| Sahil Jaiswal | 2022IMT-099 |

**Supervisor:** Prof. Kiran Kumar Pattanaik, Dept. of Information Technology, ABV-IIITM Gwalior

---

## 📚 References

- de Gélis et al. — *Deep Clustering and Contrastive Learning for 3D Change Detection*
- Chai et al. — *Density-Adaptive Geometric Change Detection*
- Pang et al. — *SVM/RF-based Supervised Point Cloud Labeling*
- Stathoulopoulos et al. — *Point-to-Voxel Hybrid Change Detection*

---

## 📄 License

This project is submitted as a B.Tech thesis at ABV-IIITM Gwalior. Code is available under the [MIT License](LICENSE).
