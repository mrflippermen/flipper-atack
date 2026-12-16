# Práctica forense · Dos equipos y seis registros

El equipo de soporte recibió dos exportaciones que cubren el mismo intervalo.
En una aparecen un dispositivo externo y una conexión permitida. La otra
contiene un evento con el mismo número que uno de la primera. Tu tarea es
reconstruir el orden y decidir qué observaciones se sostienen con esos datos.

Desde la raíz del repositorio, usa Python 3.11 o posterior. Todo el ejercicio
funciona con la biblioteca estándar y los dos XML ficticios incluidos.
En Windows puedes sustituir `python3` por `py -3` si usas el lanzador de Python.

```sh
python3 -m dfir dfir/examples/aula.xml dfir/examples/control.xml
```

## Preguntas

1. ¿Cuántos equipos aparecen entre las 14:30 y las 14:35 UTC? Localiza el segundo
   registro cronológico dentro de su archivo de origen.
2. Hay dos eventos con ID 4688. ¿Qué cambia entre sus campos de origen?
3. ¿Qué ocurrió primero en PC-01, el acceso a un objeto o la conexión permitida?
   ¿Basta esa secuencia para afirmar que se transfirió el objeto?

<details>
<summary>Ver solución</summary>

| Hora UTC | Equipo | Origen | ID | Observación |
| --- | --- | --- | ---: | --- |
| 14:30:00 | PC-01 | F1/2 | 6416 | Dispositivo externo reconocido |
| 14:30:02 | PC-02 | F2/1 | 4688 | Sin clasificar |
| 14:30:05.123456700 | PC-01 | F1/3 | 4688 | Creación de proceso |
| 14:30:10.000000100 | PC-01 | F1/4 | 4663 | Acceso a objeto |
| 14:30:10.000000200 | PC-01 | F1/1 | 5156 | Conexión permitida |
| 14:35:00 | PC-01 | F1/5 | 1102 | Registro de seguridad borrado |

F2/1 es el primer registro del segundo archivo, [control.xml](examples/control.xml).
Pertenece al canal Application y a un proveedor ficticio. Solo el 4688 del canal
Security con el proveedor de auditoría de Windows se clasifica aquí como creación
de proceso.

En [aula.xml](examples/aula.xml) el registro 203 precede al 204 por 100 ns según
las marcas de tiempo. Eso establece el orden registrado. Para demostrar una
transferencia haría falta relacionar el objeto, el proceso y el contenido
transmitido. Los seis registros del ejercicio no aportan esa evidencia.

</details>

## Informe y trazabilidad

```sh
python3 -m dfir --json dfir/examples/aula.xml dfir/examples/control.xml
python3 -m unittest discover -s tests -v
```

El JSON contiene dos listas. En `sources` se registra el número de cada fuente,
el SHA-256 de los bytes leídos y la cantidad de eventos. En `events` cada fila
conserva la fuente, la posición original desde 1 y el número de registro de
Windows. Así, F1/4 se puede localizar aunque cambie el orden temporal.

Los alias PC-01, PC-02 y siguientes se asignan en orden de lectura, antes de
ordenar las filas y sin distinguir mayúsculas. Pueden cambiar entre ejecuciones
si cambia el orden de entrada. Los eventos repetidos se conservan. Los empates
mantienen el orden de los archivos y de las filas.

La salida omite nombres de equipos, rutas, nombres de proveedores y contenido
de `EventData` y `UserData`. Las fechas, números de registro y huellas aún
pueden relacionarse con el original. Mantén los informes reales en privado.

## Llevar el caso al Flipper Zero

La [app de Flipper Zero](../flipper/README.md) ya incluye los seis eventos.
Para preparar un caso diferente, utiliza `--flipper caso.fdr` con tus XML.
La exportación de tarjeta conserva el orden de la cronología y omite las
huellas SHA-256 y los números de registro. Guarda el informe JSON por separado
si necesitas esos valores.

## Entradas admitidas

Se leen de 1 a 16 archivos XML locales de hasta 16 MiB cada uno. Cada documento
debe contener un `Event` o un contenedor `Events` con uno o más elementos
`Event`. Se admite el espacio de nombres de eventos de Windows o XML sin espacio
de nombres. Los archivos EVTX binarios requieren exportación previa a XML.

Bajo `System` se requiere una aparición de cada campo.

| Campo | Formato |
| --- | --- |
| `Provider/@Name`, `Channel`, `Computer` | Texto con contenido |
| `EventID`, `EventRecordID` | Enteros decimales sin signo de 16 y 64 bits, respectivamente |
| `TimeCreated/@SystemTime` | Fecha y hora como `2026-11-10T09:30:00-05:00`, con zona obligatoria y hasta 9 decimales de segundo |

El lector acepta hasta 32 niveles, 200 000 elementos por documento y 64 atributos
por elemento. Rechaza declaraciones DTD y limita cada campo leído a 512 caracteres.
Si falla una fuente, el proceso devuelve el código 2 y escribe el diagnóstico
en la salida de errores. Solo se imprime el informe si se validan todas las fuentes.

## Referencias de Microsoft

[Esquema de eventos](https://learn.microsoft.com/windows/win32/wes/eventschema-elements)
y descripciones de los eventos
[6416](https://learn.microsoft.com/windows/security/threat-protection/auditing/event-6416),
[4688](https://learn.microsoft.com/windows/security/threat-protection/auditing/event-4688),
[4663](https://learn.microsoft.com/windows/security/threat-protection/auditing/event-4663),
[5156](https://learn.microsoft.com/windows/security/threat-protection/auditing/event-5156)
y [1102](https://learn.microsoft.com/windows/security/threat-protection/auditing/event-1102).
