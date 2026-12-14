# Bebengers · cierre de trailer

Animación de cierre estilo trailer (25 s, 1920×1080, 30 fps, con sonido):
luz verde que se enciende detrás de un emblema-vitral con una **B**, letras gigantes
en silueta que pasan frente a la cámara, golpe del título metálico **BEBENGERS / DOOMSDAY**,
"Véala en CUNA VISION", la fecha y una cuenta regresiva. Remata con un sonajero.

- `config.js` — textos (título, subtítulo, estudio, fecha, cuenta regresiva) y tiempos. Lo único que hay que tocar.
- `index.html` — la animación. Abrirla en el navegador la reproduce en bucle (sin sonido).
- `sonido.py` — música y efectos sintetizados que siguen los tiempos de `config.js`.
- `generar.sh` — graba todo y deja `bebengers.mp4`:  `bash generar.sh`  (~5 min).

Fuentes: Russo One y Orbitron (licencia OFL, en `fuentes/`).
