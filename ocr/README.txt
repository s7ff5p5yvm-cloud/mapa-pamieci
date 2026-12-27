Optional on-device OCR. No user images or text leave the device. Vendor assets:
Tesseract.js 7.0.0 (tesseract.min.js, worker.min.js) from https://cdn.jsdelivr.net/npm/tesseract.js@7.0.0/dist/
Tesseract.js-core 7.0.0 (tesseract-core-lstm.wasm.js) from https://cdn.jsdelivr.net/npm/tesseract.js-core@7.0.0/
Polish fast model: https://tessdata.projectnaptha.com/4.0.0_fast/pol.traineddata.gz (Tesseract tessdata_fast).
All OCR assets are downloaded lazily on the first attempt and cached locally. Apache 2.0 licenses are included.
