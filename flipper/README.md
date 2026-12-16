# Flippermen DFIR para Flipper Zero

Consulta una cronología desde los botones del Flipper. La app incluye seis
eventos de ejemplo y puede leer un caso de la microSD. Funciona con el
dispositivo desconectado y no usa el modo teclado USB.

## Instalar

1. Copia `flippermen_dfir.fap` a `/apps/Tools/` en la microSD. Mantén el nombre del archivo.
2. Abre **Apps → Tools → Flippermen DFIR**.
3. Sin un archivo de caso, aparece **DEMO** con la primera de seis filas.
   Para comprobar la precisión, ve a la cuarta fila, pulsa OK y avanza una
   vez. Las fracciones de segundo pasan de `.000000100` a `.000000200`.

| Botón | Acción |
| --- | --- |
| Izquierda o derecha | Retrocede o avanza. Al pasar un extremo vuelve al otro. |
| Arriba o abajo | Salta al primer o al último evento. |
| OK | Cambia entre el resumen y el detalle con fecha, hora UTC y origen. |
| Atrás | Cierra la aplicación. |

## Preparar otro caso

Desde la raíz del repositorio, crea un archivo nuevo con el [lector de XML](../dfir/README.md).
Este ejemplo usa solo el equipo del aula y genera cinco filas.

```sh
python3 -m dfir --flipper caso.fdr dfir/examples/aula.xml
```

Copia el resultado a `/apps_data/flippermen_dfir/caso.fdr` de la microSD y
vuelve a abrir la aplicación. Crea la carpeta si hace falta. El encabezado
**MICROSD** identifica un archivo externo. Para volver a la demo, mueve el
archivo de caso fuera de esa carpeta.

La exportación admite entre 1 y 64 filas, sin recortes ni sobrescritura de un
archivo existente. Cada fila incluye la hora en UTC, el número del equipo,
el ID y la clasificación del evento, la fuente y la posición original. Las
fechas y posiciones pueden identificar actividad real. Conserva la tarjeta
y el informe de origen en privado.

El lector comprueba el tamaño, formato, fecha, orden y correspondencia entre
ID y etiqueta. Si la lectura falla, verás un aviso. Pulsa OK para entrar
en la demo sin modificar el archivo de la tarjeta. Para recuperar el caso,
vuelve a exportarlo desde los XML originales.

## Compilación y pruebas

Se compiló con [uFBT](https://github.com/flipperdevices/flipperzero-ufbt)
0.2.6 y el SDK oficial 1.5.1, destino F7 y API 88.2. Si tu firmware requiere
otra versión de la API, selecciona un SDK compatible en uFBT y recompila.

Con uFBT instalado y el SDK configurado, ejecuta estos comandos desde la raíz.

```sh
cd flipper
ufbt
```

El resultado queda en `dist/flippermen_dfir.fap`. Desde la raíz, ejecuta
`python3 -m unittest discover -s tests -v`. Con un compilador C11 disponible
como `cc`, las pruebas comparan la demo integrada con los dos XML, simulan
los botones en el modelo y comprueban límites y errores de formato. Para
verificar la interfaz física, prueba la instalación y el cambio de caso en
el dispositivo.

[Documentación de aplicaciones FAP](https://developer.flipper.net/flipperzero/doxygen/apps_on_sd_card.html)
