const Jimp = require('jimp');

Jimp.read('public/logo-black.png')
  .then(image => {
    // Scan all pixels
    image.scan(0, 0, image.bitmap.width, image.bitmap.height, function(x, y, idx) {
      const red   = this.bitmap.data[idx + 0];
      const green = this.bitmap.data[idx + 1];
      const blue  = this.bitmap.data[idx + 2];
      
      // If the pixel is very dark (black background)
      if (red < 15 && green < 15 && blue < 15) {
        this.bitmap.data[idx + 3] = 0; // Make it completely transparent
      } else {
        // Boost the color brightness slightly (increase by 20% as requested)
        this.bitmap.data[idx + 0] = Math.min(255, red * 1.2);
        this.bitmap.data[idx + 1] = Math.min(255, green * 1.2);
        this.bitmap.data[idx + 2] = Math.min(255, blue * 1.2);
      }
    });
    
    // Save as a new transparent PNG
    return image.writeAsync('public/logo-transparent.png');
  })
  .then(() => {
    console.log('Background removed and colors boosted successfully.');
  })
  .catch(err => {
    console.error('Error processing image:', err);
  });
