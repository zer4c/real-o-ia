export type PreparedImage = { rgb: Float32Array; preview: string; width: number; height: number; inputSize: number };
/** Sample cell centers, composite transparency on white, and never crop. */
export async function prepareImage(file: File, inputSize = 128): Promise<PreparedImage> {
  if (!Number.isInteger(inputSize) || inputSize < 1 || inputSize > 1024) throw new Error('Tamaño de entrada inválido.');
  if (!['image/jpeg','image/png','image/webp'].includes(file.type)) {
    throw new Error('Selecciona una imagen JPG, PNG o WebP.');
  }
  if (file.size > 15 * 1024 * 1024) throw new Error('La imagen supera 15 MB. Elige un archivo más pequeño.');
  let bitmap: ImageBitmap;
  try { bitmap = await createImageBitmap(file, { imageOrientation: 'from-image', premultiplyAlpha: 'none' }); }
  catch { throw new Error('No se pudo abrir la imagen. Prueba con otro JPG, PNG o WebP.'); }
  try {
    const { width, height } = bitmap;
    if (width * height > 40_000_000) throw new Error('La imagen supera 40 megapíxeles. Reduce su tamaño y vuelve a subirla.');
    const canvas = document.createElement('canvas');
    canvas.width = width; canvas.height = height;
    const ctx = canvas.getContext('2d', { willReadFrequently: true });
    if (!ctx) throw new Error('El navegador no permite procesar esta imagen.');
    ctx.fillStyle = '#fff'; ctx.fillRect(0,0,width,height); ctx.drawImage(bitmap,0,0);
    const pixels = ctx.getImageData(0,0,width,height).data;
    const small = document.createElement('canvas'); small.width = inputSize; small.height = inputSize;
    const smallCtx = small.getContext('2d');
    if (!smallCtx) throw new Error(`No se pudo crear la vista de ${inputSize} × ${inputSize}.`);
    const image = smallCtx.createImageData(inputSize,inputSize);
    const rgb = new Float32Array(inputSize*inputSize*3);
    for (let y = 0; y < inputSize; y++) for (let x = 0; x < inputSize; x++) {
      const sy = Math.min(Math.floor((y+0.5)*height/inputSize), height-1);
      const sx = Math.min(Math.floor((x+0.5)*width/inputSize), width-1);
      const src = (sy*width+sx)*4, dst = (y*inputSize+x)*4;
      for (let c = 0; c < 3; c++) {
        image.data[dst+c] = pixels[src+c];
        rgb[(y*inputSize+x)*3+c] = pixels[src+c]/255;
      }
      image.data[dst+3] = 255;
    }
    smallCtx.putImageData(image,0,0);
    return { rgb, preview: small.toDataURL('image/png'), width, height, inputSize };
  } finally { bitmap.close(); }
}
