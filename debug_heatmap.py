"""Temporary debug script to trace heatmap data flow."""
import pandas as pd
import plotly.graph_objects as go
import csv
import os

upload_dir = "uploads"
files = os.listdir(upload_dir) if os.path.exists(upload_dir) else []
print("Files in uploads:", files)

if not files:
    print("No files found in uploads directory")
    exit()

filepath = os.path.join(upload_dir, files[0])

try:
    with open(filepath, "r") as f:
        sample = f.read(1024)
    delimiter = csv.Sniffer().sniff(sample).delimiter
except Exception:
    delimiter = ","

print("Delimiter:", repr(delimiter))

df = pd.read_csv(filepath, delimiter=delimiter)
print()
print("=== df.dtypes ===")
print(df.dtypes)
print()
print("=== df.head(3) ===")
print(df.head(3))
print()

numeric_df = df.select_dtypes(include=["number"])
print("=== numeric_df.columns (after select_dtypes) ===")
print(numeric_df.columns.tolist())
print("numeric_df.shape:", numeric_df.shape)
print()

# Simulate the heatmap code path exactly
numeric_df = numeric_df.apply(pd.to_numeric, errors="coerce")
numeric_df_after_dropna = numeric_df.dropna(axis=1, how="all")
print("After to_numeric + dropna(how=all):")
print("  columns:", numeric_df_after_dropna.columns.tolist())
print("  shape:", numeric_df_after_dropna.shape)
print()

corr_matrix = numeric_df_after_dropna.corr().fillna(0)
print("=== corr_matrix ===")
print("shape:", corr_matrix.shape)
print("columns:", corr_matrix.columns.tolist())
print("isna sum:", corr_matrix.isna().sum().sum())
print()
print(corr_matrix.round(2))
print()

# Test the exact go.Heatmap call
col_labels = corr_matrix.columns.tolist()
idx_labels = corr_matrix.index.tolist()
z_data = corr_matrix.values.tolist()

print("col_labels:", col_labels)
print("idx_labels:", idx_labels)
print("z_data row count:", len(z_data))
if z_data:
    print("z_data[0]:", z_data[0])

heatmap = go.Figure(
    data=go.Heatmap(
        z=z_data,
        x=col_labels,
        y=idx_labels,
        colorscale="Plasma",
        zmin=-1,
        zmax=1,
        text=corr_matrix.round(2).values.tolist(),
        texttemplate="%{text}"
    )
)

heatmap_html = heatmap.to_html(full_html=False, include_plotlyjs=False)
print()
print("heatmap_html generated:", bool(heatmap_html))
print("heatmap_html length:", len(heatmap_html))

# Check if include_plotlyjs=False is the issue
heatmap_html_with_js = heatmap.to_html(full_html=False, include_plotlyjs=True)
print("heatmap_html WITH plotlyjs length:", len(heatmap_html_with_js))

# Save a standalone test to verify rendering
with open("debug_heatmap_test.html", "w") as f:
    f.write(heatmap.to_html(full_html=True))
print()
print("Saved debug_heatmap_test.html - open it in browser to verify heatmap renders")
