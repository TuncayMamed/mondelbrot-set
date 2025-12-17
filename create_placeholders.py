from PIL import Image, ImageDraw, ImageFont
import os

def create_placeholder_image(filename, width=300, height=300, text=None):
    # Create a new image with white background
    img = Image.new('RGB', (width, height), color='lightblue')
    d = ImageDraw.Draw(img)
    
    # Draw a rectangle to represent the product
    d.rectangle([50, 50, width-50, height-50], fill='lightgray', outline='black', width=2)
    
    # Add text if provided
    if text:
        # Try to use a default font, fallback to default if not available
        try:
            font = ImageFont.truetype("DejaVuSans.ttf", 20)
        except:
            font = ImageFont.load_default()
        
        # Calculate text position to center it
        text_bbox = d.textbbox((0, 0), text, font=font)
        text_width = text_bbox[2] - text_bbox[0]
        text_height = text_bbox[3] - text_bbox[1]
        text_x = (width - text_width) // 2
        text_y = (height - text_height) // 2
        
        d.text((text_x, text_y), text, fill='black', font=font)
    else:
        # Add default text
        d.text((width//2 - 40, height//2 - 10), "Product", fill='black')
    
    # Save the image
    img.save(filename)
    print(f"Created placeholder image: {filename}")

# Create placeholder images for our products
placeholder_images = [
    "laptop.jpg",
    "phone.jpg",
    "mug.jpg",
    "book.jpg",
    "headphones.jpg",
    "tshirt.jpg",
    "default.jpg"
]

# Create the images in the uploads directory
for img_name in placeholder_images:
    filepath = f"static/uploads/{img_name}"
    create_placeholder_image(filepath, text=img_name.split('.')[0].title())

print("All placeholder images created successfully!")