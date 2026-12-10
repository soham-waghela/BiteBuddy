import io
import uuid
from pathlib import Path

from fastapi import UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError

RECIPE_IMAGE_DIR = Path(__file__).resolve().parent.parent / "media" / "recipes"

MAX_BYTES = 3 * 1024 * 1024   # 3 MB
MAX_DIMENSION = 6000          # biggest width or height we accept, in pixels
OUTPUT_WIDTH = 1200           # saved photos are shrunk to fit inside 1200 x 1200
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}


async def save_recipe_image(upload: UploadFile) -> str:
    # 1. Size: read one byte more than the limit, so a huge file is noticed
    #    without loading all of it.
    data = await upload.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Image must be 3 MB or smaller")

    # 2. Is it really an image? Judged by its contents, not by its file name.
    try:
        image = Image.open(io.BytesIO(data))
        if image.format not in ALLOWED_FORMATS:
            raise ValueError("Image must be a PNG, JPG or WebP file")
        if image.width > MAX_DIMENSION or image.height > MAX_DIMENSION:
            raise ValueError("Image is too large (maximum 6000 x 6000 pixels)")
        image.load()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise ValueError("That file is not a valid image")

    # 3. Fix sideways phone photos, and remove transparency.
    image = ImageOps.exif_transpose(image)
    if image.mode in ("RGBA", "LA", "P"):
        image = image.convert("RGBA")
        background = Image.new("RGB", image.size, (255, 255, 255))
        background.paste(image, mask=image.split()[-1])
        image = background
    else:
        image = image.convert("RGB")

    # 4. Shrink (never enlarge) and save a fresh copy under a random name.
    image.thumbnail((OUTPUT_WIDTH, OUTPUT_WIDTH))
    RECIPE_IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}.jpg"
    image.save(RECIPE_IMAGE_DIR / filename, "JPEG", quality=85)
    return filename


def delete_recipe_image(filename: str | None) -> None:
    if not filename or Path(filename).name != filename:
        return
    (RECIPE_IMAGE_DIR / filename).unlink(missing_ok=True)