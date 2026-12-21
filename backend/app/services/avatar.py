"""Turn uploaded photos into small WebP images (profile photos, support screenshots)."""
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError

SIZE = 256
MAX_UPLOAD_BYTES = 2 * 1024 * 1024  # the browser shrinks bigger photos first
MAX_PIXELS = 40_000_000  # refuse decompression bombs early


class InvalidImage(ValueError):
    pass


def make_image(raw: bytes, max_side: int, *, square: bool = False, quality: int = 82):
    """Re-encode an upload as WebP; returns (bytes, width, height).

    square=True center-crops to max_side x max_side; otherwise the image is only
    scaled down so its longest side is at most max_side. Re-encoding drops all
    metadata (EXIF, GPS location) from the original photo.
    """
    try:
        with Image.open(BytesIO(raw)) as img:
            if img.format not in ("JPEG", "PNG", "WEBP", "GIF", "HEIF", "MPO"):
                raise InvalidImage("unsupported format")
            if img.width * img.height > MAX_PIXELS:
                raise InvalidImage("image too large")
            img = ImageOps.exif_transpose(img)  # phone photos store rotation in EXIF
            img = img.convert("RGB")
            if square:
                img = ImageOps.fit(img, (max_side, max_side), Image.Resampling.LANCZOS)
            else:
                img.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
            out = BytesIO()
            img.save(out, "WEBP", quality=quality, method=4)
            return out.getvalue(), img.width, img.height
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise InvalidImage(str(exc)) from exc


def make_avatar(raw: bytes) -> bytes:
    """Center-crop to a square 256x256 WebP profile photo."""
    return make_image(raw, SIZE, square=True)[0]
