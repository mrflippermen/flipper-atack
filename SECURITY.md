# Cómo comunicar un problema de seguridad

Para errores del lector de eventos, indica el commit, la versión de Python y el
resultado esperado. Incluye únicamente un ejemplo inventado que reproduzca el
problema. Puedes partir de [los XML del aula](dfir/examples/).

Si el problema afecta a datos privados o a la seguridad de alguien, usa la
opción **Report a vulnerability** de la pestaña **Security** si está disponible.
Si no aparece, solicita al [mantenedor](https://github.com/mrflippermen) un
canal privado sin describir el hallazgo en público. Evita adjuntar capturas
reales, registros, credenciales o información de terceros.

## Antes de contribuir

- Guarda las exportaciones locales en `evidence/` y los informes en `reports/`.
  Para los ejemplos versionados usa exclusivamente datos ficticios.
- Revisa los archivos preparados con `git diff --cached --stat`. Las reglas de
  exclusión solo se aplican a archivos que Git aún no rastrea.
- Si ya publicaste datos privados, avisa al mantenedor de forma privada. Retirar
  el archivo de una rama deja accesibles las versiones anteriores en el historial.

Las pruebas cubren [el lector de eventos](dfir/), la exportación y el modelo
de [la app para Flipper Zero](flipper/). Los módulos históricos y la interfaz
física del dispositivo quedan fuera de esas pruebas.
