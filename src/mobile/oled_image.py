"""Convert an image into a monochrome 128×64 SSD1306 frame."""
from base64 import b64encode


def encode_oled_image(path):
    from PIL import Image, ImageOps

    width, height = 128, 64
    with Image.open(path) as image:
        thumbnail = ImageOps.contain(image.convert("L"), (width, height))
    canvas = Image.new("L", (width, height))
    canvas.paste(thumbnail, ((width - thumbnail.width) // 2, (height - thumbnail.height) // 2))
    pixels = canvas.convert("1").load()
    frame = bytearray(width * height // 8)
    for y in range(height):
        for x in range(width):
            if pixels[x, y]:
                frame[(y // 8) * width + x] |= 1 << (y % 8)
    return b64encode(frame).decode("ascii")
