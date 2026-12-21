// Client-side photo handling shared by Settings (profile photo) and Support (screenshots).

export const MAX_PHOTO_BYTES = 2 * 1024 * 1024; // server limit
export const MAX_SOURCE_BYTES = 30 * 1024 * 1024; // bigger files are not even tried

// Phone photos are often 3-6 MB: shrink them in the browser (JPEG, longest
// side maxSide px) so they fit under the 2 MB limit. The server re-encodes them.
export async function shrinkPhoto(file, maxSide = 1024) {
  if (file.size <= MAX_PHOTO_BYTES) return file;
  try {
    const bitmap = await createImageBitmap(file, { imageOrientation: "from-image" });
    const scale = Math.min(1, maxSide / Math.max(bitmap.width, bitmap.height));
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(bitmap.width * scale);
    canvas.height = Math.round(bitmap.height * scale);
    canvas.getContext("2d").drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    bitmap.close?.();
    const blob = await new Promise((resolve) => canvas.toBlob(resolve, "image/jpeg", 0.9));
    return blob ? new File([blob], "photo.jpg", { type: "image/jpeg" }) : file;
  } catch {
    return file; // cannot decode here: let the server decide
  }
}
