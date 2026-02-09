Asset Transformation Tool 

Overview
The Asset Transformation Tool is a Python-based system that generates multiple banner creatives from a single layered PSD file.
It uses the structural information available in PSD layers to intelligently crop, scale, and reposition visual assets across different banner resolutions.
The system avoids image-based object detection and OCR, focusing instead on deterministic layout logic driven by aspect ratios and predefined priorities.


Supported Output Resolutions
Name	Resolution
Banner_970x90	970 × 90
Banner_728x90	728 × 90
Banner_468x60	468 × 60
Banner_160x600	160 × 600
Banner_200x200	200 × 200
Banner_300x250	300 × 250
These correspond to common digital advertising formats.

project/
│
├── input/
│   └── sample_master.psd
│
├── output/
│   ├── Banner_970x90.jpg
│   ├── Banner_728x90.jpg
│   ├── ...
│   └── preview_cropped.jpg
│
├── main.py
└── README.md



Approach  

1. PSD-Based Asset Extraction :
The tool reads a layered PSD file using psd-tools
Only visible and renderable layers are considered
Each layer is classified based on naming conventions

2. Layer Classification :
Layers are categorized into:
Logo
Text
Image
Social media
Background
Other
This classification enables priority-based layout decisions.

3. Content-Aware Cropping : 
Large layers often contain excessive empty space.
To address this, the tool:
Crops transparent regions using bounding boxes
Adds padding where required (e.g., logos)
Converts social icons into square formats
Reduces layer dimensions before layout

4. Aspect Ratio Analysis :
Each target resolution is classified as:
Wide: width significantly greater than height
Tall: height significantly greater than width
Balanced: near-square
Layout strategy is selected based on this classification. 

5. Layout Strategy :
Wide banners
Elements are placed left-to-right with priority given to logo and text.
Tall banners
Elements are stacked top-to-bottom to maintain readability.
Balanced banners
Elements are arranged in a compact, centered layout.
The system does not enforce strict design rules; placement is heuristic-based to ensure visual clarity. 

6. Scaling and Placement :
Each layer is scaled relative to the target canvas
Aspect ratios are preserved
Maximum space occupation per element is limited
Alpha compositing is used for correct transparency handling

7. Output Generation :
For each resolution:
JPG and PNG versions are generated
Files are stored in an output directory
A combined preview image is created for visual verification