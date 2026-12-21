"""Turn an uploaded photo into a small square WebP profile image."""
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

SIZE = 256
MAX_UPLOAD_BYTES = 2 * 1024 * 1024  # the browser shrinks bigger photos first
MAX_PIXELS = 40_000_000  # refuse decompression bombs early


class InvalidImage(ValueError):
    pass


def make_avatar(raw: bytes) -> bytes:
    """Center-crop to a square, resize to 256x256 and re-encode as WebP.

    Re-encoding drops all metadata (EXIF, GPS location) from the original photo.
    """
    try:
        with Image.open(BytesIO(raw)) as img:
            if img.format not in ("JPEG", "PNG", "WEBP", "GIF", "HEIF", "MPO"):
                raise InvalidImage("unsupported format")
            if img.width * img.height > MAX_PIXELS:
                raise InvalidImage("image too large")
            img = ImageOps.exif_transpose(img)  # phone photos store rotation in EXIF
            img = img.convert("RGB")
            img = ImageOps.fit(img, (SIZE, SIZE), Image.Resampling.LANCZOS)
            out = BytesIO()
            img.save(out, "WEBP", quality=82, method=4)
            return out.getvalue()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise InvalidImage(str(exc)) from exc
