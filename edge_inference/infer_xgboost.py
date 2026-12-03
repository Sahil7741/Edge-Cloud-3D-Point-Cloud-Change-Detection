import os
import time
import gc
import pickle
import psutil
import numpy as np
from plyfile import PlyData, PlyElement
from scipy.spatial import cKDTree

def get_storage_size(file_path):
    if not os.path.exists(file_path):
        return 0.0
    return os.path.getsize(file_path) / (1024 * 1024)

def measure_stage(stage_name, func, *args):
    print(f"\nStage: {stage_name}...")
    process = psutil.Process()
    start_mem = process.memory_info().rss / (1024 * 1024)
    start_time = time.time()
    start_cpu = process.cpu_percent(interval=None)

    result = func(*args)

    end_time = time.time()
    end_cpu = process.cpu_percent(interval=None)
    end_mem = process.memory_info().rss / (1024 * 1024)

    exec_time = (end_time - start_time) * 1000
    mem_used = end_mem - start_mem
    normalized_cpu = ((end_cpu + start_cpu) / 2) / psutil.cpu_count()

    print(f"   Done | RAM Δ={mem_used:.2f}MB, CPU={normalized_cpu:.2f}%, Time={exec_time:.2f}ms")
    return result, (mem_used, normalized_cpu, exec_time)

def load_ply(path):
    print(f"\n   Loading PLY: {path}")
    ply = PlyData.read(path)
    element_names = [el.name for el in ply.elements]
    data = ply['vertex'].data if 'vertex' in element_names else ply['params'].data

    points = np.zeros((len(data), 3), dtype=np.float32)
    points[:, 0] = data['x']
    points[:, 1] = data['y']
    points[:, 2] = data['z']
    colors = np.zeros((len(data), 3), dtype=np.float32)
    colors[:, 0] = data['red'] / 255.0
    colors[:, 1] = data['green'] / 255.0
    colors[:, 2] = data['blue'] / 255.0

    print(f"   Loaded {len(points)} points\n")
    return points, colors

def remove_outliers(points, colors, nb_neighbors=20, std_ratio=2.0):
    print(f"   Removing outliers...")
    tree = cKDTree(points)
    dists, _ = tree.query(points, k=nb_neighbors+1)
    dists = dists[:, 1:]
    mean_dists = np.mean(dists, axis=1)
    avg = np.mean(mean_dists)
    std = np.std(mean_dists)
    mask = mean_dists <= avg + std_ratio * std
    points_filtered = points[mask]
    colors_filtered = colors[mask]
    print(f"   After outlier removal: {len(points_filtered)} points remain (removed {np.sum(~mask)})")
    return points_filtered, colors_filtered

def voxel_downsample(points, colors, voxel_size=0.05):
    print(f"   Applying voxel downsampling (voxel={voxel_size})")
    voxel_grid = np.round(points / voxel_size).astype(np.int32)
    unique_indices = np.unique(voxel_grid, axis=0, return_index=True)[1]
    print(f"   Downsampled to {len(unique_indices)} points")
    return points[unique_indices], colors[unique_indices]

def preprocess(points):
    print("   Preprocessing (centering + normalization)")
    points -= np.mean(points, axis=0)
    norm = np.linalg.norm(points, axis=1).max()
    points /= norm if norm > 0 else 1
    return points

def extract_features(points0, colors0, points1, colors1):
    print("   Extracting features:")
    print("      - Nearest neighbor distances")
    print("      - Local neighborhood distances")
    print("      - Color differences")
    tree = cKDTree(points0)
    distances = np.full(len(points0), np.inf, dtype=np.float32)
    nn_indices = np.full(len(points0), -1, dtype=np.int32)
    for i in range(len(points1)):
        dist, idx = tree.query(points1[i], k=1)
        distances[idx] = np.sqrt(dist)
        nn_indices[idx] = i
    finite_d = distances[np.isfinite(distances)]
    max_d = np.max(finite_d) if len(finite_d) else 1.0
    distances[~np.isfinite(distances)] = max_d * 100
    nn_dists = np.zeros(len(points0), dtype=np.float32)
    for i in range(len(points0)):
        dist, _ = tree.query(points0[i], k=5)
        nn_dists[i] = np.mean(np.sqrt(dist[1:]))
    mapped_colors = np.zeros_like(colors0)
    valid = nn_indices != -1
    mapped_colors[valid] = colors1[nn_indices[valid]]
    color_diff = np.linalg.norm(colors0 - mapped_colors, axis=1)
    color_diff[~valid] = np.max(color_diff[valid]) * 100 if np.any(valid) else 1.0
    print(f"   Feature matrix shape: {len(points0)} x 3")
    return np.column_stack((distances, nn_dists, color_diff))

def save_colored_ply_manual(filename, points, labels):
    print(f"   Saving {len(points)} points with labels → {filename}")
    verts = []
    for i in range(len(points)):
        x, y, z = points[i]
        r, g, b = (0, 255, 0) if labels[i] == 0 else (255, 0, 0)
        verts.append((x, y, z, r, g, b))
    vertex = np.array(verts, dtype=[
        ('x', 'f4'), ('y', 'f4'), ('z', 'f4'),
        ('red', 'u1'), ('green', 'u1'), ('blue', 'u1')
    ])
    el = PlyElement.describe(vertex, 'vertex')
    PlyData([el], text=True).write(filename)

scene_path = "IEEE_Dataset_V2_Lid05_MS/1-Lidar05/Test/LyonS3"
model_path = "XGBoost_Classifier_model.pkl"

print("Storage Usage (MB):")
print(f"  Model: {get_storage_size(model_path):.2f}\n")

stage_stats = {}
process = psutil.Process()
global_start_mem = process.memory_info().rss / (1024 * 1024)
global_start_time = time.time()
global_start_cpu = process.cpu_percent(interval=None)

def process_clouds():
    points0, colors0 = load_ply(os.path.join(scene_path, "pointCloud0.ply"))
    points0, colors0 = remove_outliers(points0, colors0)
    points0, colors0 = voxel_downsample(points0, colors0)
    points0 = preprocess(points0)

    points1, colors1 = load_ply(os.path.join(scene_path, "pointCloud1.ply"))
    points1, colors1 = remove_outliers(points1, colors1)
    points1, colors1 = voxel_downsample(points1, colors1)
    points1 = preprocess(points1)

    return points0, colors0, points1, colors1

(points0, colors0, points1, colors1), stage_stats["Load+Preprocess"] = measure_stage("Loading & Preprocessing Point Clouds", process_clouds)
X, stage_stats["Feature Extraction"] = measure_stage("Feature Extraction", extract_features, points0, colors0, points1, colors1)

del points1, colors1
gc.collect()

def load_model():
    print(f"   Loading model: {model_path}\n")
    with open(model_path, "rb") as f:
        return pickle.load(f)

model, stage_stats["Model Load"] = measure_stage("Model Loading", load_model)
y_pred, stage_stats["Prediction"] = measure_stage("Prediction", model.predict, X)

np.savetxt("inferred_labels.txt", y_pred, fmt="%d")
del X, model
gc.collect()

_, stage_stats["Save Result"] = measure_stage("Saving Output", save_colored_ply_manual, "output_colored.ply", points0, y_pred)
del points0, y_pred
gc.collect()

global_end_time = time.time()
global_end_cpu = process.cpu_percent(interval=None)
global_end_mem = process.memory_info().rss / (1024 * 1024)
total_time = (global_end_time - global_start_time) * 1000
total_ram = global_end_mem - global_start_mem
total_cpu = ((global_end_cpu + global_start_cpu) / 2) / psutil.cpu_count()

print("\nPipeline Completed")
print("\nResource Usage Summary:")
print(f"{'Stage':30s} | {'RAM Δ (MB)':>10s} | {'CPU (%)':>8s} | {'Time (ms)':>10s}")
print("-"*65)
for stage, (ram, cpu, t) in stage_stats.items():
    print(f"{stage:30s} | {ram:10.2f} | {cpu:8.2f} | {t:10.2f}")
print("-"*65)
print(f"{'TOTAL (all stages)':30s} | {total_ram:10.2f} | {total_cpu:8.2f} | {total_time:10.2f}")
