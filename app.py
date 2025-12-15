from flask import Flask, render_template
import numpy as np
import matplotlib.pyplot as plt
import io
import base64

app = Flask(__name__)

def mandelbrot(h, w, maxit=20):
    """Mandelbrot set hesaplama fonksiyonu"""
    y, x = np.ogrid[-1.4:1.4:h*1j, -2:0.8:w*1j]
    c = x + y*1j
    z = c
    divtime = maxit + np.zeros(z.shape, dtype=int)
    
    for i in range(maxit):
        z = z**2 + c
        diverge = z*np.conj(z) > 2**2           
        div_now = diverge & (divtime==maxit) 
        divtime[div_now] = i
        z[diverge] = 2                     
    return divtime

def generate_mandelbrot_image():
    """Mandelbrot set görseli oluşturur ve base64 olarak döndürür"""
    plt.figure(figsize=(10, 8))
    plt.imshow(mandelbrot(400, 400))
    plt.axis('off')
    plt.title('Mandelbrot Set', fontsize=16, pad=20)
    
    # Memory buffer'a kaydet
    buffer = io.BytesIO()
    plt.savefig(buffer, format='png', bbox_inches='tight', 
                facecolor='white', edgecolor='none')
    buffer.seek(0)
    
    # Base64'e çevir
    image_png = buffer.getvalue()
    buffer.close()
    plt.close()
    
    graphic = base64.b64encode(image_png)
    graphic = graphic.decode('utf-8')
    
    return graphic

@app.route('/')
def index():
    """Ana sayfa"""
    mandelbrot_image = generate_mandelbrot_image()
    return render_template('index.html', mandelbrot_image=mandelbrot_image)

@app.route('/about')
def about():
    """Hakkında sayfası"""
    return render_template('about.html')

@app.route('/contact')
def contact():
    """İletişim sayfası"""
    return render_template('contact.html')

if __name__ == '__main__':
    app.run(debug=True, host='localhost', port=5000)