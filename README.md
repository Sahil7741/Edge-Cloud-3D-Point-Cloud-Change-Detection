# 🌐 3D Point Cloud Change Detection — Edge–Cloud Pipeline

> **B.Tech Project (BTP) | ABV-IIITM Gwalior | Department of Information Technology**  
> Supervised by **Prof. Kiran Kumar Pattanaik**

[![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python)](https://www.python.org/)
[![Open3D](https://img.shields.io/badge/Open3D-0.17+-green)](http://www.open3d.org/)
[![XGBoost](https://img.shields.io/badge/XGBoost-2.0+-orange?logo=xgboost)](https://xgboost.ai/)
[![License](https://img.shields.io/badge/License-MIT-lightgrey)](LICENSE)

---

## 📌 Overview

This project presents an **end-to-end Edge–Cloud integrated pipeline** for **bitemporal 3D point cloud change detection** — automatically identifying what changed between two 3D scans of the same urban scene (new buildings, demolitions, vegetation changes, etc.).

Training runs on cloud (Kaggle), while the lightweight inference model is deployed directly on a **Raspberry Pi 4B** — enabling low-cost, on-site field analysis without cloud dependency.

---

## 🏗️ Pipeline Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLOUD (Kaggle)                           │
│                                                                 │
│  Raw .ply Files (Urb3DCD)                                       │
│        │                                                        │
│        ▼                                                        │
│  ┌─────────────┐   ┌──────────────────┐   ┌─────────────────┐  │
│  │ Custom PLY  │──▶│  Preprocessing   │──▶│Feature Engineer-│  │
│  │  Parser     │   │  • SOR           │   │ing              │  │
│  │ (plyfile)   │   │  • Voxel Down-   │   │• C2C Distance   │  │
│  └─────────────┘   │    sampling      │   │• NN Distance    │  │
│                    │  • ICP Align.    │   │• Color Diff     │  │
│                    └──────────────────┘   └────────┬────────┘  │
│                                                    │           │
│                    ┌──────────────────────┐        │           │
│                    │  Train 4 ML Models   │◀───────┘           │
│                    │  • Random Forest     │                     │
│                    │  • Logistic Regr.    │                     │
│                    │  • KNN               │                     │
│                    │  • XGBoost ✓ (best)  │                     │
│                    └──────────┬───────────┘                     │
└───────────────────────────────┼─────────────────────────────────┘
                                │ Export .pkl model
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                     EDGE (Raspberry Pi 4B)                      │
│                                                                 │
│  Load model.pkl + 3 feature values per point                    │
│        │                                                        │
│        ▼                                                        │
│  Inference → inferred_labels.txt + output_colored.ply           │
└─────────────────────────────────────────────────────────────────┘
```

---

## 📂 Repository Structure

```
3D-Point-Cloud/
│
├── 📓 beetp.ipynb              # Main pipeline notebook (preprocessing → training)
├── 📓 point-cloud-2.ipynb      # Extended experiments and model comparison
│
├── 📁 docs/
│   ├── protocol.py             # TCP/UDP sync protocol (compression, checksums, diffs)
│   ├── receiver.py             # GUI receiver with real-time notepad sync
│   └── deep_learning_models_explored.txt  # Notes on DL alternatives (PointNet++, GCN, KPConv, F2S3)
│
├── 📁 outputs/
│   ├── inferred_labels.txt     # Per-point binary predictions (0 = unchanged, 1 = changed)
│   └── sample_output.ply       # Color-coded point cloud visualizing detected changes
│
├── requirements.txt
├── .gitignore
└── README.md
```

> **Note:** Trained model `.pkl` files are excluded from this repo due to size constraints (Random Forest = 1.72 GB, XGBoost = 2.3 MB). Retrain using `beetp.ipynb` on Kaggle with the Urb3DCD dataset.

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

| Feature | Formula | Detects |
|---------|---------|---------|
| **C2C Distance** | $d = \min_{p_1} \|p_0 - p_1\|_2$ | Geometric displacement (new structures) |
| **Nearest Neighbor Distance** | $d_{NN} = \min_{p \neq p_i} \|p_i - p\|_2$ | Local density changes |
| **Color Difference** | $\sqrt{(ΔR)^2 + (ΔG)^2 + (ΔB)^2}$ | Appearance changes (paint, vegetation) |

### Model Comparison

| Model | Model Size | Edge Deployable | Notes |
|-------|-----------|----------------|-------|
| Random Forest | **1.72 GB** | ❌ | Best accuracy, impractical for Pi |
| K-Nearest Neighbors | 46 MB | ⚠️ | Borderline |
| **XGBoost** | **2.3 MB** | ✅ | **Selected for deployment** |
| Logistic Regression | 1.3 KB | ✅ | Fastest, lowest accuracy |

Evaluation metrics: **Accuracy, F1-Score, Precision, Recall + RAM/CPU/Inference time on Pi**

---

## 🚀 Quick Start

### 1. Clone & Install

```bash
git clone https://github.com/v1572a/3D-Point-Cloud.git
cd 3D-Point-Cloud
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

### 4. Raspberry Pi Inference

Copy the exported model and `beetp.ipynb`'s inference cell to your Pi:
```python
import joblib
model = joblib.load('xgboost_model.pkl')
predictions = model.predict(features)  # features: [c2c_dist, nn_dist, color_diff]
```

---

## 📊 Results

- Processed **150,000–170,000 points** per urban scene
- XGBoost achieved high F1-score at only **2.3 MB** model size
- Successfully ran inference on **Raspberry Pi 4B** with minimal RAM and CPU usage
- Output: `inferred_labels.txt` (binary per-point labels) + color-coded `.ply` visualization

---

## 🧠 Deep Learning Alternatives Explored

Four Siamese-architecture deep learning models were studied (see `docs/deep_learning_models_explored.txt`):

| Model | Architecture |
|-------|-------------|
| **SimaPointNet++** | Siamese PointNet++ with hierarchical feature extraction |
| **SiamGCN** | Siamese Graph Convolutional Network |
| **SiameseKPConv** | Siamese Kernel Point Convolution |
| **F2S3** | Feature-to-Segment Siamese Network |

These were not deployed as they are computationally prohibitive for edge devices.

---

## 📁 Bonus: Real-Time Sync Protocol (`docs/`)

`protocol.py` and `receiver.py` implement a **real-time TCP notepad syncing tool** (side project):
- `zlib` compression + Base64 transport
- SHA-256 checksums for integrity verification  
- Line-level differential patch updates
- `PySimpleGUI` receiver GUI with UDP broadcast discovery

---

## 👥 Team

| Name | Roll No. |
|------|----------|
| Kusuma Rushikesh | 2022IMT-065 |
| **Narsingoji Vamshidhar** | **2022IMT-077** |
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
