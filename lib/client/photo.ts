"use client";
import { MAX_PHOTO_BYTES } from "@/lib/shared";

type Kind = { mime: "image/jpeg" | "image/png" | "image/webp"; ext: "jpg" | "png" | "webp" };

/** Real file type by magic bytes (not by the file name). */
export async function sniffImage(file: Blob): Promise<Kind | null> {
  const b = new Uint8Array(await file.slice(0, 12).arrayBuffer());
  if (b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff) return { mime: "image/jpeg", ext: "jpg" };
  if (b[0] === 0x89 && b[1] === 0x50 && b[2] === 0x4e && b[3] === 0x47) return { mime: "image/png", ext: "png" };
  const s = (a: number, z: number) => String.fromCharCode(...b.slice(a, z));
  if (s(0, 4) === "RIFF" && s(8, 12) === "WEBP") return { mime: "image/webp", ext: "webp" };
  return null;
}

/** Shrinks large phone photos (max 1600 px, JPEG 0.85) to save upload time and AI tokens. Keeps the original if not smaller. */
export async function shrink(file: File): Promise<Blob> {
  if (file.size < 1_200_000) return file;
  try {
    const bmp = await createImageBitmap(file, { imageOrientation: "from-image" });
    const scale = Math.min(1, 1600 / Math.max(bmp.width, bmp.height));
    const canvas = document.createElement("canvas");
    canvas.width = Math.round(bmp.width * scale);
    canvas.height = Math.round(bmp.height * scale);
    const ctx = canvas.getContext("2d");
    if (!ctx) return file;
    ctx.fillStyle = "#fff";
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    ctx.drawImage(bmp, 0, 0, canvas.width, canvas.height);
    const blob = await new Promise<Blob | null>((r) => canvas.toBlob(r, "image/jpeg", 0.85));
    return blob && blob.size < file.size ? blob : file;
  } catch {
    return file;
  }
}

export type PhotoCheck = { ok: true } | { ok: false; message: string };

export async function checkPhoto(file: File): Promise<PhotoCheck> {
  if (file.size > MAX_PHOTO_BYTES) return { ok: false, message: "Снимката е над 5 MB. Изберете по-малка снимка." };
  if (!(await sniffImage(file))) return { ok: false, message: "Позволени са само снимки JPG, JPEG, PNG или WEBP." };
  return { ok: true };
}

/** Uploads to our own API (/api/photos stores it on the server volume). Returns the stored path. */
export async function uploadPhoto(file: File): Promise<string> {
  const blob = await shrink(file);
  const kind = await sniffImage(blob);
  if (!kind || blob.size > MAX_PHOTO_BYTES) throw new Error("INVALID_PHOTO");
  const form = new FormData();
  form.append("photo", new File([blob], `photo.${kind.ext}`, { type: kind.mime }));
  const res = await fetch("/api/photos", { method: "POST", body: form });
  const data = (await res.json().catch(() => null)) as { ok?: boolean; path?: string } | null;
  if (!res.ok || !data?.ok || !data.path) throw new Error("UPLOAD_FAILED");
  return data.path;
}
