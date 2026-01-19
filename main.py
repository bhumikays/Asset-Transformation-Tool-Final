#!/usr/bin/env python3
"""
SMART CROPPING Banner Generator
Handles 2000x2000 logos and social media by cropping them intelligently
"""

import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from psd_tools import PSDImage

class SmartCroppingBannerGenerator:
    def __init__(self, psd_path: str):
        self.psd_path = Path(psd_path)
        self.layers = []
        self.load_and_preprocess()
        
        self.target_sizes = [
            ('Banner_970x90', (970, 90)),
            ('Banner_728x90', (728, 90)),
            ('Banner_468x60', (468, 60)),
            ('Banner_160x600', (160, 600)),
            ('Banner_200x200', (200, 200)),
            ('Banner_300x250', (300, 250))
        ]
    
    def load_and_preprocess(self):
        """Load PSD and preprocess large layers"""
        if not self.psd_path.exists():
            print(f"❌ PSD not found: {self.psd_path}")
            return
        
        psd = PSDImage.open(self.psd_path)
        print(f"📁 Loaded: {self.psd_path.name} ({psd.width}x{psd.height})")
        print("\n🔍 Preprocessing layers...")
        
        for layer in psd:
            if not layer.visible:
                continue
            
            try:
                img = layer.composite()
                if not img or img.size[0] < 10 or img.size[1] < 10:
                    continue
                
                # Classify layer
                name_lower = layer.name.lower()
                if 'logo' in name_lower:
                    layer_type = 'logo'
                elif 'social' in name_lower:
                    layer_type = 'social'
                elif any(x in name_lower for x in ['text', 'title', 'headline']):
                    layer_type = 'text'
                elif any(x in name_lower for x in ['image', 'photo', 'picture']):
                    layer_type = 'image'
                elif any(x in name_lower for x in ['background', 'bg']):
                    layer_type = 'background'
                else:
                    layer_type = 'other'
                
                # Check if this is a HUGE layer that needs cropping
                processed_img = self.preprocess_large_layer(img, layer_type, layer.name)
                
                self.layers.append({
                    'name': layer.name,
                    'type': layer_type,
                    'image': processed_img,
                    'original_size': img.size,
                    'processed_size': processed_img.size
                })
                
                print(f"   {self.get_icon(layer_type)} {layer.name:25} {img.size[0]:4}x{img.size[1]:3} → {processed_img.size[0]:4}x{processed_img.size[1]:3}")
                
            except Exception as e:
                print(f"   ⚠️  Skipped {layer.name}: {str(e)[:50]}")
        
        print(f"\n📊 Processed {len(self.layers)} layers")
    
    def preprocess_large_layer(self, img: Image.Image, layer_type: str, layer_name: str) -> Image.Image:
        """Preprocess large layers (2000x2000) by cropping to content"""
        original_w, original_h = img.size
        
        # Only process if layer is very large
        if original_w < 500 and original_h < 500:
            return img
        
        print(f"      ⚙️  Preprocessing {layer_type} ({original_w}x{original_h})...")
        
        if layer_type == 'logo':
            return self.crop_logo(img)
        elif layer_type == 'social':
            return self.crop_social_media(img)
        elif layer_type == 'text':
            return self.crop_text(img)
        else:
            return self.crop_to_content(img)
    
    def crop_logo(self, img: Image.Image) -> Image.Image:
        """Crop logo to remove empty space around it"""
        if img.mode == 'RGBA':
            # Get bounding box of non-transparent pixels
            bbox = img.getbbox()
            if bbox:
                # Add some padding (10% of size)
                pad_x = int((bbox[2] - bbox[0]) * 0.1)
                pad_y = int((bbox[3] - bbox[1]) * 0.1)
                
                new_bbox = (
                    max(0, bbox[0] - pad_x),
                    max(0, bbox[1] - pad_y),
                    min(img.width, bbox[2] + pad_x),
                    min(img.height, bbox[3] + pad_y)
                )
                
                cropped = img.crop(new_bbox)
                print(f"         ✂️  Cropped logo: {img.size} → {cropped.size}")
                return cropped
        
        # If no transparency or cropping failed, try content-based cropping
        return self.crop_to_content(img)
    
    def crop_social_media(self, img: Image.Image) -> Image.Image:
        """Crop social media icons - usually centered content"""
        if img.mode == 'RGBA':
            # Get bounding box
            bbox = img.getbbox()
            if bbox:
                # For social media, keep it square if possible
                width = bbox[2] - bbox[0]
                height = bbox[3] - bbox[1]
                
                # Make it square by expanding the smaller dimension
                if width > height:
                    diff = width - height
                    new_bbox = (
                        bbox[0],
                        max(0, bbox[1] - diff//2),
                        bbox[2],
                        min(img.height, bbox[3] + diff//2)
                    )
                else:
                    diff = height - width
                    new_bbox = (
                        max(0, bbox[0] - diff//2),
                        bbox[1],
                        min(img.width, bbox[2] + diff//2),
                        bbox[3]
                    )
                
                # Ensure we don't go out of bounds
                new_bbox = (
                    max(0, new_bbox[0]),
                    max(0, new_bbox[1]),
                    min(img.width, new_bbox[2]),
                    min(img.height, new_bbox[3])
                )
                
                cropped = img.crop(new_bbox)
                print(f"         ✂️  Cropped social: {img.size} → {cropped.size}")
                return cropped
        
        # If RGBA cropping failed, try to make it square
        return self.make_square(img)
    
    def crop_text(self, img: Image.Image) -> Image.Image:
        """Crop text layers tightly"""
        if img.mode == 'RGBA':
            bbox = img.getbbox()
            if bbox:
                # Tight crop for text
                cropped = img.crop(bbox)
                print(f"         ✂️  Cropped text: {img.size} → {cropped.size}")
                return cropped
        
        return img
    
    def crop_to_content(self, img: Image.Image) -> Image.Image:
        """Generic content-based cropping"""
        if img.mode == 'RGBA':
            bbox = img.getbbox()
            if bbox:
                # Add small padding
                pad = 20
                new_bbox = (
                    max(0, bbox[0] - pad),
                    max(0, bbox[1] - pad),
                    min(img.width, bbox[2] + pad),
                    min(img.height, bbox[3] + pad)
                )
                return img.crop(new_bbox)
        
        # Convert to grayscale to find content
        gray = img.convert('L')
        
        # Find edges (simplified)
        import numpy as np
        arr = np.array(gray)
        
        # Find rows and columns with content
        row_sum = arr.sum(axis=1)
        col_sum = arr.sum(axis=0)
        
        # Threshold (adjust based on your images)
        row_thresh = row_sum.max() * 0.1
        col_thresh = col_sum.max() * 0.1
        
        rows = np.where(row_sum > row_thresh)[0]
        cols = np.where(col_sum > col_thresh)[0]
        
        if len(rows) > 0 and len(cols) > 0:
            bbox = (cols[0], rows[0], cols[-1], rows[-1])
            return img.crop(bbox)
        
        return img
    
    def make_square(self, img: Image.Image) -> Image.Image:
        """Make image square by cropping center"""
        width, height = img.size
        
        if width == height:
            return img
        
        # Crop to center square
        if width > height:
            left = (width - height) // 2
            return img.crop((left, 0, left + height, height))
        else:
            top = (height - width) // 2
            return img.crop((0, top, width, top + width))
    
    def get_icon(self, layer_type: str) -> str:
        icons = {
            'logo': '🏢', 'social': '🌐', 'text': '📝',
            'image': '🖼️', 'background': '🎭', 'other': '✨'
        }
        return icons.get(layer_type, '📄')
    
    def create_banner(self, width: int, height: int) -> Image.Image:
        """Create banner with preprocessed layers"""
        canvas = Image.new('RGB', (width, height), (255, 255, 255))
        
        # Get layers
        logo_layer = next((l for l in self.layers if l['type'] == 'logo'), None)
        social_layer = next((l for l in self.layers if l['type'] == 'social'), None)
        text_layer = next((l for l in self.layers if l['type'] == 'text'), None)
        image_layer = next((l for l in self.layers if l['type'] == 'image'), None)
        
        # Choose layout
        is_wide = width > height * 2
        is_tall = height > width * 2
        
        if is_wide:
            return self.layout_wide(canvas, width, height, logo_layer, social_layer, text_layer, image_layer)
        elif is_tall:
            return self.layout_tall(canvas, width, height, logo_layer, social_layer, text_layer, image_layer)
        else:
            return self.layout_square(canvas, width, height, logo_layer, social_layer, text_layer, image_layer)
    
    def layout_wide(self, canvas, width, height, logo, social, text, image):
        """Wide banner layout"""
        x_pos = 20
        
        # 1. LOGO - BIG on left
        if logo:
            img = logo['image']
            # Scale logo to 70% of banner height
            scale = (height * 0.7) / img.height
            new_w = int(img.width * scale)
            new_h = int(img.height * scale)
            
            # Don't make too wide
            if new_w > width * 0.3:
                scale = (width * 0.3) / img.width
                new_w = int(img.width * scale)
                new_h = int(img.height * scale)
            
            y_pos = (height - new_h) // 2
            resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            canvas = self.paste_layer(canvas, resized, x_pos, y_pos)
            x_pos += new_w + 30
        
        # 2. SOCIAL - BIG after logo
        if social:
            img = social['image']
            # Scale social to 60% of banner height
            scale = (height * 0.6) / img.height
            new_w = int(img.width * scale)
            new_h = int(img.height * scale)
            
            y_pos = (height - new_h) // 2
            resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            canvas = self.paste_layer(canvas, resized, x_pos, y_pos)
            x_pos += new_w + 30
        
        # 3. IMAGE - If space
        if image and x_pos < width * 0.6:
            img = image['image']
            scale = (height * 0.5) / img.height
            new_w = int(img.width * scale)
            new_h = int(img.height * scale)
            
            y_pos = (height - new_h) // 2
            resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            canvas = self.paste_layer(canvas, resized, x_pos, y_pos)
            x_pos += new_w + 20
        
        # 4. TEXT - Right side
        if text and x_pos < width * 0.8:
            img = text['image']
            max_width = width - x_pos - 20
            scale = max_width / img.width
            new_w = int(img.width * scale)
            new_h = int(img.height * scale)
            
            if new_h > height * 0.6:
                scale = (height * 0.6) / img.height
                new_w = int(img.width * scale)
                new_h = int(img.height * scale)
            
            y_pos = (height - new_h) // 2
            resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            canvas = self.paste_layer(canvas, resized, x_pos, y_pos)
        
        return canvas
    
    def layout_tall(self, canvas, width, height, logo, social, text, image):
        """Tall banner layout"""
        y_pos = 40
        
        # 1. LOGO - Top center
        if logo:
            img = logo['image']
            scale = (width * 0.4) / img.width
            new_w = int(img.width * scale)
            new_h = int(img.height * scale)
            
            x_pos = (width - new_w) // 2
            resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            canvas = self.paste_layer(canvas, resized, x_pos, y_pos)
            y_pos += new_h + 40
        
        # 2. IMAGE - Below logo
        if image:
            img = image['image']
            scale = (width * 0.6) / img.width
            new_w = int(img.width * scale)
            new_h = int(img.height * scale)
            
            x_pos = (width - new_w) // 2
            resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            canvas = self.paste_layer(canvas, resized, x_pos, y_pos)
            y_pos += new_h + 40
        
        # 3. SOCIAL - Center, square
        if social and y_pos < height * 0.7:
            img = social['image']
            social_size = int(width * 0.5)
            
            resized = img.resize((social_size, social_size), Image.Resampling.LANCZOS)
            x_pos = (width - social_size) // 2
            canvas = self.paste_layer(canvas, resized, x_pos, y_pos)
            y_pos += social_size + 40
        
        # 4. TEXT - Bottom
        if text and y_pos < height - 100:
            img = text['image']
            scale = (width * 0.7) / img.width
            new_w = int(img.width * scale)
            new_h = int(img.height * scale)
            
            x_pos = (width - new_w) // 2
            y_pos = height - new_h - 40
            resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            canvas = self.paste_layer(canvas, resized, x_pos, y_pos)
        
        return canvas
    
    def layout_square(self, canvas, width, height, logo, social, text, image):
        """Square banner layout"""
        min_dim = min(width, height)
        
        # LOGO - Top left
        if logo:
            img = logo['image']
            logo_size = min_dim * 0.4
            scale = logo_size / max(img.width, img.height)
            new_w = int(img.width * scale)
            new_h = int(img.height * scale)
            
            resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            canvas = self.paste_layer(canvas, resized, 20, 20)
        
        # SOCIAL - Bottom left
        if social:
            img = social['image']
            social_size = min_dim * 0.3
            scale = social_size / max(img.width, img.height)
            new_w = int(img.width * scale)
            new_h = int(img.height * scale)
            
            resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            canvas = self.paste_layer(canvas, resized, 20, height - new_h - 20)
        
        # IMAGE - Center
        if image:
            img = image['image']
            image_size = min_dim * 0.5
            scale = image_size / max(img.width, img.height)
            new_w = int(img.width * scale)
            new_h = int(img.height * scale)
            
            x_pos = (width - new_w) // 2
            y_pos = (height - new_h) // 2
            resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            canvas = self.paste_layer(canvas, resized, x_pos, y_pos)
        
        # TEXT - Top right
        if text:
            img = text['image']
            text_size = min_dim * 0.35
            scale = text_size / max(img.width, img.height)
            new_w = int(img.width * scale)
            new_h = int(img.height * scale)
            
            resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
            canvas = self.paste_layer(canvas, resized, width - new_w - 20, 20)
        
        return canvas
    
    def paste_layer(self, canvas: Image.Image, layer: Image.Image, x: int, y: int) -> Image.Image:
        """Paste with transparency"""
        if layer.mode == 'RGBA':
            if canvas.mode != 'RGBA':
                canvas_rgba = canvas.convert('RGBA')
            else:
                canvas_rgba = canvas
            
            temp = Image.new('RGBA', canvas_rgba.size, (0, 0, 0, 0))
            temp.paste(layer, (x, y), layer)
            canvas = Image.alpha_composite(canvas_rgba, temp)
            return canvas.convert('RGB')
        else:
            if layer.mode != 'RGB':
                layer = layer.convert('RGB')
            canvas.paste(layer, (x, y))
            return canvas
    
    def generate_all(self):
        """Generate all banners"""
        output_dir = Path('output')
        output_dir.mkdir(exist_ok=True)
        
        print(f"\n{'='*70}")
        print("🚀 GENERATING BANNERS WITH SMART CROPPING")
        print("="*70)
        
        for name, (width, height) in self.target_sizes:
            print(f"\n📐 Creating {name} ({width}x{height})...")
            
            try:
                banner = self.create_banner(width, height)
                
                # Save
                jpg_path = output_dir / f"{name}.jpg"
                png_path = output_dir / f"{name}.png"
                
                banner.save(jpg_path, 'JPEG', quality=95, optimize=True)
                banner.save(png_path, 'PNG', compress_level=6)
                
                size_kb = jpg_path.stat().st_size / 1024
                print(f"   ✅ {name}.jpg ({size_kb:.1f}KB)")
                print(f"   ✅ {name}.png")
                
            except Exception as e:
                print(f"   ❌ Failed: {e}")
        
        # Create preview
        self.create_preview(output_dir)
        
        print(f"\n✅ All done! Check: {output_dir}")
    
    def create_preview(self, output_dir: Path):
        """Create preview"""
        try:
            preview = Image.new('RGB', (1200, 700), (240, 240, 240))
            draw = ImageDraw.Draw(preview)
            
            x, y = 30, 50
            max_h = 0
            
            for name, (width, height) in self.target_sizes:
                jpg_path = output_dir / f"{name}.jpg"
                if jpg_path.exists():
                    img = Image.open(jpg_path)
                    
                    scale = 0.6 if height <= 100 else 0.5
                    new_w = int(width * scale)
                    new_h = int(height * scale)
                    
                    if x + new_w > 1170:
                        x = 30
                        y += max_h + 60
                        max_h = 0
                    
                    preview.paste(img.resize((new_w, new_h)), (x, y))
                    draw.text((x, y + new_h + 5), name, fill=(0, 0, 0))
                    
                    x += new_w + 30
                    max_h = max(max_h, new_h)
            
            # Add title
            title = f"Preview - Cropped Layers"
            draw.text((30, 20), title, fill=(0, 0, 0))
            
            preview_path = output_dir / 'preview_cropped.jpg'
            preview.save(preview_path, 'JPEG', quality=90)
            print(f"\n📊 Preview: {preview_path}")
            
        except Exception as e:
            print(f"⚠️  No preview: {e}")


def main():
    print("="*80)
    print("🎯 SMART CROPPING BANNER GENERATOR")
    print("="*80)
    print("This version:")
    print("• Automatically crops 2000x2000 logos and social media")
    print("• Removes empty space around layers")
    print("• Makes layers the right size BEFORE scaling")
    print("="*80)
    
    psd_path = Path('input/sample_master.psd')
    
    if not psd_path.exists():
        print(f"\n❌ PSD not found: {psd_path}")
        print(f"\n📁 Place file at: input/sample_master.psd")
        Path('input').mkdir(exist_ok=True)
        Path('output').mkdir(exist_ok=True)
        return
    
    print(f"\n⚡ Processing: {psd_path.name}")
    generator = SmartCroppingBannerGenerator(str(psd_path))
    generator.generate_all()
    
    print("\n" + "="*80)
    print("✅ Check if logos and social media are now visible!")
    print("   If still small, we can adjust the cropping parameters.")
    print("="*80)


if __name__ == "__main__":
    main()