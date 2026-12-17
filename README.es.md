# ALE Tattoos: una galería de tatuajes sin conexión para tu estudio

*[Read in English](README.md)*

ALE Tattoos convierte una carpeta con tus diseños de tatuajes en **un solo archivo HTML** que lleva todos los
diseños dentro. Cópialo a un teléfono, una tableta o una computadora y ábrelo con el navegador. No necesita
Internet, ni aplicación, ni servidor: funciona en un local sin señal y desde una memoria USB.

Nació como el catálogo de ALE TATTOS, un pequeño estudio de tatuajes. Lo hemos preparado para que cualquier
estudio pueda usarlo.

![La galería de ejemplo en un teléfono y en una computadora](docs/screenshots/overview.png)

## Qué tienen los clientes y los tatuadores

- **Explorar** por categoría, buscar por palabra o por número de diseño, ordenar por destacados, por número o
  al azar.
- **Favoritos**: toca el corazón. En *Solo mis favoritos* escribes el nombre del cliente, descargas la lista en
  un archivo `.txt` con los números de los diseños y empiezas una selección nueva para el siguiente cliente.
- **Presentar**: muestra solo el diseño, a pantalla completa y con la pantalla encendida. *Girar* lo voltea para
  quien está sentado enfrente.
- **Ampliar y descargar**: toca un diseño para verlo a tamaño real y guárdalo como imagen.
- **Recuerda dónde estabas** cuando vuelves a abrir el archivo.
- Se puede usar mientras carga: en las galerías grandes una barra muestra el progreso y los diseños aparecen
  solos.
- En español y en inglés; para otro idioma basta con copiar un archivo.

## Haz tu propia galería

Necesitas Python 3.9 o más reciente y la biblioteca Pillow:

```
python -m pip install Pillow
```

1. **Copia el estudio de ejemplo.** Copia la carpeta `example-shop` y ponle el nombre de tu estudio, por ejemplo
   `mi-estudio`. Borra lo que hay dentro de `mi-estudio/designs/` y borra `ids.json`, `designs.csv` y
   `sources.json` (describen los diseños de ejemplo).
2. **Pon tus diseños.** Dentro de `mi-estudio/designs/` crea una carpeta por categoría, como `Flores`,
   `Calaveras`, `Letras`, y pon dentro tus imágenes (JPG, PNG o WebP). Un número al principio del nombre de la
   carpeta marca el orden y no se muestra: `1 Flores` va antes que `2 Calaveras`.
   El nombre del archivo es el título del diseño: `rosa-roja.jpg` aparece como *Rosa roja*.
3. **Edita `mi-estudio/shop.json`**: el nombre del estudio, el texto de bienvenida, las tres frases cortas bajo
   la bienvenida (o ninguna), los colores y `"language": "es"` o `"en"`. Cualquier texto se puede escribir una
   vez o una vez por idioma: `"name": {"es": "LÍNEA NEGRA", "en": "BLACK LINE"}`.
4. **Arma la galería:**

   ```
   python build.py mi-estudio
   ```

   Se crea `mi-estudio/<TU-ESTUDIO>.html`. Añade `--lite` para un archivo más pequeño para teléfonos antiguos
   (imágenes a 800 px), y `--lang es` o `--lang en` para el otro idioma.
5. **Ábrela en el teléfono.** Copia el archivo `.html` al teléfono (cable USB, memoria USB, Bluetooth o una
   carpeta compartida). En Android entra en *Archivos*, búscalo y usa *Abrir con* → *Chrome*. En una
   computadora, haz doble clic. Si el archivo es grande, espera a que termine de copiarse antes de abrirlo.

Cada diseño recibe un número (por ejemplo `D-0012`) que no cambia cuando añades, mueves o renombras imágenes,
así la lista guardada de un cliente sigue señalando los mismos diseños. Los números se guardan en
`mi-estudio/ids.json`: conserva ese archivo.

### Opcional: títulos, palabras de búsqueda y estilos

Añade `mi-estudio/designs.csv` para dar mejores títulos o palabras de búsqueda:

```
file,title,tags,style
1 Flores/IMG_2041.jpg,Rosa roja con daga,rosa;daga;tradicional,unisex
2 Calaveras/calavera3.png,Calavera mexicana,calavera;día de muertos,
```

- `file` es la ruta dentro de `designs/`.
- `tags` son palabras de búsqueda extra, separadas por `;`.
- `style` es opcional: `unisex`, `femenino` o `masculino` (o `feminine`, `masculine`). Si al menos un diseño
  tiene estilo, la galería muestra los filtros *Unisex / Femenino / Masculino*; si no, quedan ocultos.
- Para un segundo idioma añade columnas con el idioma tras un punto: `title.en`, `tags.en`.

Añade `mi-estudio/categories.csv` para dar a las categorías un nombre distinto al de su carpeta, o en dos
idiomas:

```
folder,label,label.en
1 Flores,Flores y plantas,Flowers and plants
```

La misma imagen en dos carpetas es un solo diseño en las dos categorías.

### Opcional: añadir un paquete de diseños de otra procedencia

```
python add_packs.py mi-estudio ruta/al/paquete --name "Nombre del paquete" --license "CC0-1.0" --url https://...
```

Copia las imágenes del paquete a `designs/` (sus subcarpetas pasan a ser categorías, o van a `--category`),
salta las que ya tienes, pone en blanco los fondos transparentes y anota el paquete en `sources.json`. El cuadro
*Acerca del catálogo* de la galería muestra el paquete, su licencia y un enlace.

**Añade solo diseños que tengas derecho a usar**: tus propios dibujos, dibujos con permiso de su autor o paquetes
cuya licencia permita copiarlos y compartirlos (CC0, dominio público). Una etiqueta de licencia en una página de
descargas no es una prueba: comprueba de dónde salen las imágenes.

## Galerías grandes

Todas las imágenes van dentro del archivo, así que pesa más o menos lo que pesan tus imágenes. Unos cientos de
fotos de dibujos hechas con el teléfono pueden dar un archivo de varios cientos de MB.

- El programa reduce las imágenes de más de 2400 px (se cambia con `maxImageSide` en `shop.json`).
- `--lite` crea un archivo mucho más pequeño; entrega los dos y usa el ligero en teléfonos antiguos.
- En un teléfono, la primera vez que se abre un archivo grande puede tardar un minuto. La galería se puede usar
  desde el principio y una barra abajo muestra el progreso.

## El estudio de ejemplo

`example-shop/` trae 80 diseños que podemos compartir:

| Colección | Diseños | Licencia |
|---|---|---|
| [Paquete inicial InkTrial](https://huggingface.co/datasets/ipsilondev/inktrial-packs), de Ipsilon Developments (dibujado por un programa) | 58 | CC0 1.0 |
| [Cartas del tarot de 1909](https://huggingface.co/datasets/inlineresearch/tarot-1909-dataset), dibujadas por Pamela Colman Smith, arcanos mayores | 22 | Dominio público |

Ármalo con `python build.py example-shop --lang es` y abre `example-shop/TU-ESTUDIO-es.html`.

## Archivos

| Ruta | Qué es |
|---|---|
| `build.py` | Arma la galería a partir de la carpeta del estudio. |
| `add_packs.py` | Añade un paquete de diseños y anota su procedencia y su licencia. |
| `template/gallery.html` | La página de la galería, con `{{marcadores}}` que rellena `build.py`. |
| `template/locales/es.json`, `en.json` | Todos los textos de la galería. Copia uno para añadir un idioma. |
| `template/fonts/` | Barlow Condensed ExtraBold y su licencia (SIL Open Font License 1.1). |
| `example-shop/` | Una carpeta de estudio completa para copiar. |
| `tests/smoke.mjs` | Abre una galería en Chrome sin ventana, la comprueba y hace capturas. |

## Privacidad

La galería nunca se conecta a nada: las reglas de la página prohíben cualquier conexión. Los favoritos y el
lugar donde te quedaste se guardan solo en ese navegador y en ese dispositivo.

## Licencia

El código y la plantilla tienen la [licencia MIT](LICENSE). Los diseños de ejemplo conservan sus propias
licencias (arriba) y la tipografía tiene la SIL Open Font License 1.1 (`template/fonts/OFL.txt`); consulta [NOTICE.md](NOTICE.md). Tus diseños
siguen siendo tuyos: armar una galería con esta plantilla no les pone ninguna licencia.

Hecho por [EdgeVenture](https://edgeventure.uk).
