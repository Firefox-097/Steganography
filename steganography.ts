const MAGIC = new Uint8Array([0x53, 0x54, 0x47, 0x32]); // "STG2"
const HEADER_BYTES = 12; // magic (4), UTF-8 payload length (4), checksum (4)

/**
 * Hides a UTF-8 message in the red-channel LSBs. A magic prefix, byte length,
 * and checksum make decodeMessage reject arbitrary images instead of displaying
 * random pixel bits as a message.
 */
export async function encodeMessage(imageDataUrl: string, message: string): Promise<string> {
  const image = await loadImage(imageDataUrl);
  const { canvas, context, data } = imagePixels(image);
  const payload = new TextEncoder().encode(message);
  const frame = new Uint8Array(HEADER_BYTES + payload.length);
  frame.set(MAGIC, 0);
  new DataView(frame.buffer).setUint32(4, payload.length, false);
  new DataView(frame.buffer).setUint32(8, crc32(payload), false);
  frame.set(payload, HEADER_BYTES);

  const capacityBytes = Math.floor(data.length / 4 / 8);
  if (frame.length > capacityBytes) {
    throw new Error(`Message is too large for this image. Maximum payload: ${capacityBytes - HEADER_BYTES} bytes.`);
  }

  writeBytesToRedLsb(data, frame);
  context.putImageData(new ImageData(new Uint8ClampedArray(data), canvas.width, canvas.height), 0, 0);
  return canvas.toDataURL('image/png');
}

/** Returns a message only when it was encoded by this framing scheme intact. */
export async function decodeMessage(imageDataUrl: string): Promise<string> {
  const image = await loadImage(imageDataUrl);
  const { data } = imagePixels(image);
  const capacityBytes = Math.floor(data.length / 4 / 8);
  if (capacityBytes < HEADER_BYTES) return 'No hidden message found.';

  const header = readBytesFromRedLsb(data, HEADER_BYTES);
  if (!MAGIC.every((value, index) => header[index] === value)) {
    return 'No hidden message found.';
  }

  const view = new DataView(header.buffer);
  const payloadLength = view.getUint32(4, false);
  const expectedChecksum = view.getUint32(8, false);
  if (payloadLength > capacityBytes - HEADER_BYTES) return 'No hidden message found.';

  const payload = readBytesFromRedLsb(data, HEADER_BYTES + payloadLength).slice(HEADER_BYTES);
  if (crc32(payload) !== expectedChecksum) return 'No hidden message found.';

  try {
    return `Hidden message detected: "${new TextDecoder('utf-8', { fatal: true }).decode(payload)}"`;
  } catch {
    return 'No hidden message found.';
  }
}

function imagePixels(image: HTMLImageElement): { canvas: HTMLCanvasElement; context: CanvasRenderingContext2D; data: Uint8ClampedArray } {
  const canvas = document.createElement('canvas');
  canvas.width = image.width;
  canvas.height = image.height;
  const context = canvas.getContext('2d');
  if (!context) throw new Error('Canvas is not available.');
  context.drawImage(image, 0, 0);
  return { canvas, context, data: context.getImageData(0, 0, canvas.width, canvas.height).data };
}

function loadImage(imageDataUrl: string): Promise<HTMLImageElement> {
  return new Promise((resolve, reject) => {
    const image = new Image();
    image.onload = () => resolve(image);
    image.onerror = () => reject(new Error('Could not read this image.'));
    image.src = imageDataUrl;
  });
}

function writeBytesToRedLsb(pixels: Uint8ClampedArray, bytes: Uint8Array): void {
  let bitIndex = 0;
  for (const byte of bytes) {
    for (let shift = 7; shift >= 0; shift -= 1) {
      pixels[bitIndex * 4] = (pixels[bitIndex * 4] & 0xfe) | ((byte >> shift) & 1);
      bitIndex += 1;
    }
  }
}

function readBytesFromRedLsb(pixels: Uint8ClampedArray, length: number): Uint8Array {
  const bytes = new Uint8Array(length);
  for (let index = 0; index < length; index += 1) {
    let value = 0;
    for (let shift = 7; shift >= 0; shift -= 1) {
      value |= (pixels[(index * 8 + (7 - shift)) * 4] & 1) << shift;
    }
    bytes[index] = value;
  }
  return bytes;
}

function crc32(bytes: Uint8Array): number {
  let crc = 0xffffffff;
  for (const byte of bytes) {
    crc ^= byte;
    for (let bit = 0; bit < 8; bit += 1) {
      crc = (crc >>> 1) ^ (0xedb88320 & -(crc & 1));
    }
  }
  return (crc ^ 0xffffffff) >>> 0;
}
