---
name: drawio-a-visio
description: Exporta diagramas de draw.io / diagrams.net (.drawio, .xml, .drawio.png) a Visio (.vsdx) manteniendo exactamente la forma de las flechas y la posición de los textos, con iconos en alta resolución, tarjetas con icono, sombras y leyendas, y fuente compatible con Windows. Úsala siempre que el usuario pida pasar, convertir, exportar o guardar un diagrama de draw.io a Visio o .vsdx, aunque no diga "skill" ni mencione la calidad; también cuando pida un Visio "que no se descuadre", "que las flechas no cambien" o quiera abrir en Visio un diagrama hecho en draw.io. Export draw.io diagrams to Visio VSDX preserving arrow routes and label positions.
---

# draw.io → Visio sin que se muevan flechas ni textos

El exportador VSDX de draw.io, usado tal cual, produce un Visio con los textos
desplazados, las flechas re-trazadas, los iconos minúsculos y las cabeceras de
los contenedores perdidas. Esta skill usa draw.io real (en un navegador sin
interfaz) para calcular la geometría y después la fija en el .vsdx de forma
que Visio no tenga nada que reinterpretar.

Los scripts son los de la herramienta `drawio2visio`; la versión está en
`scripts/VERSION`.

## Uso

```bash
python3 scripts/convert.py diagrama.drawio salida.vsdx --preview --no-update-check
```

- Todas las pestañas del .drawio van a **un solo .vsdx**, una página de Visio por
  pestaña con el mismo nombre (`--split` para un .vsdx por pestaña).
- `--preview` deja junto al .vsdx un `<nombre>_preview.png` por página
  (LibreOffice). Míralo siempre antes de entregar.
- `--no-update-check` siempre: en este entorno no hay clon de git que actualizar.
- La primera ejecución descarga de npm y PyPI la app de draw.io, el exportador
  de draw.io 15.7, las librerías de iconos y stencils, un Chromium y Pillow/
  cairosvg (~250 MB, caché en `~/.cache/drawio-vsdx`). No necesita acceso a
  diagrams.net.
- Si el .vsdx de salida ya existe se crea `nombre_2.vsdx`; `--overwrite` lo
  sustituye.

| Opción | Para qué |
|---|---|
| `--page A4\|A3\|Letter\|fit` | Papel (A4 por defecto). Si no cabe, la página se amplía y se avisa |
| `--orientation auto\|portrait\|landscape` | `auto` según la forma del diagrama |
| `--font "Segoe UI"` | Fuente para las que no vienen con Windows (Arial, Calibri… se conservan) |
| `--image-map map.json` | Sustituir iconos que no se encuentran (ver abajo) |
| `--page-index N` | Solo esa pestaña (0 = la primera) |
| `--no-glue` | Flechas sin pegar a las formas (Visio no las re-traza nunca) |
| `--separate-labels` | Etiquetas como cuadros de texto aparte, agrupados con su forma |
| `--no-group` | No agrupar contenedor + cabecera, icono + nombre, tarjeta + icono |
| `--workdir DIR` | Conservar los intermedios (`dump.json`, `flat.drawio`, `raw.vsdx`) |

## Qué hace (para explicarlo si preguntan)

1. `drawio_headless.mjs dump`: draw.io abre el diagrama y anota cada celda con
   su caja absoluta, la caja real de su texto, el formato de cada trozo de
   texto, el trazado de cada flecha según su enrutador, las tablas HTML
   maquetadas y las muestras de línea de las leyendas. Esa es la «verdad».
2. `flatten_for_visio.py`: copia plana en coordenadas absolutas pensada para el
   exportador; iconos rasterizados a ≥256 px conservando transparencia y
   proporción; tarjetas `label` separadas en tarjeta + icono; textos
   verticales girados.
3. `drawio_headless.mjs export`: el `VsdxExport` de draw.io sobre esa copia.
4. `post_vsdx.py`: fórmulas relativas (formas redimensionables), texto
   enriquecido, etiquetas como texto de su forma, flechas pegadas con puntos de
   conexión en el sitio exacto, grupos, esquinas redondeadas como draw.io,
   transparencias, sombras suaves de Visio y página centrada.
5. `merge_vsdx.py`: une las pestañas en un .vsdx.

## Avisos de la salida (líneas `AVISO:`)

- *icono descargado de draw.io*: el icono es más nuevo que la librería local y
  se ha bajado de GitHub. Normal.
- *imagen no encontrada localmente*: el icono viene de una URL externa o de una
  librería que no existe; su hueco queda vacío. Busca un sustituto y pásalo con
  `--image-map`, un JSON con el nombre de fichero (o la URL) como clave y una
  ruta local PNG/SVG como valor: `{"PowerBI.svg": "/ruta/power-bi.png"}`. Si el
  diseño no es igual, díselo al usuario.
- *imagen de baja resolución*: el original es pequeño y se amplía con pérdida.
- *el contenido no cabe en A4*: prueba `--orientation landscape` o `--page A3`.
- *indicador de la forma label no convertido*: `indicatorShape/indicatorImage`
  no se pasan a Visio.

## Comprobar la vista previa

- que están todos los iconos y ningún texto se parte de más ni se monta;
- que ninguna flecha cruza un texto y las cabeceras conservan título y color.

Fallos de LibreOffice que **no** son del .vsdx (en Visio salen bien): recuadro
azulado o marco detrás de los PNG con transparencia; en textos con tildes,
formato desplazado una letra o un párrafo (negrita en la primera letra de una
línea, sangría en la línea siguiente); no dibuja esquinas redondeadas,
transparencias ni sombras difuminadas.

## Qué contar al entregar

- Las flechas conservan el trazado de draw.io y están pegadas a sus formas: si
  se mueve una forma, Visio re-traza sus flechas a su manera (`--no-glue` lo
  evita a cambio de que no la sigan).
- Las etiquetas son el texto de su forma (doble clic para editarlas).
- Fuente usada, iconos sustituidos o vacíos y avisos relevantes.
- Que la comprobación se ha hecho con LibreOffice y no con Visio.

## Si algo falla

- `shape count != meta`: el exportador omitió o añadió una forma. Ejecuta con
  `--workdir` y revisa `flat.drawio`.
- Falla `npm install`: revisa la red o el proxy; las rutas de los paquetes están
  en `scripts/setup_env.py`.
