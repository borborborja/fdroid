# Publicación de Borja · Apps

Este repositorio reúne los APK originales de versiones estables públicas. Las aplicaciones se publican en GitHub Releases en sus proyectos. La dirección del catálogo y la identidad de su clave están fijadas en `catalog.yml` y `fingerprint.txt`.

## Al recibir «revisa F-Droid» o «prepara las actualizaciones»

1. Consulta la PR abierta de `bot/actualizaciones` a `main` y el último flujo `revision.yml` con GitHub CLI. Si hace falta un análisis nuevo, ejecuta `gh workflow run revision.yml` y sigue esa ejecución hasta su final. Conserva una única PR para todas las propuestas.
2. Lee el resumen de Actions y `propuestas.json` de la PR. Informa de aplicaciones nuevas, versiones, variantes y descartes. La PR es una propuesta de datos. No hagas merge desde la web de GitHub.
3. Para comprobarla sin publicar ejecuta `./publicar --ensayo` en la copia local limpia de main. Verifica los iconos, las fichas, las firmas, el código de versión, la arquitectura y el dispositivo. Para aplicaciones nuevas, coteja el certificado inicial con el proyecto de origen. La clave de neopen en el canal GitHub es histórica y pública. Comprueba el hash del APK de la publicación.
4. Si el usuario autoriza publicar, ejecuta `./publicar` en la máquina del propietario. Revisa la lista mostrada antes de confirmar con `PUBLICAR`. El comando firma el índice, sube el resultado a la misma PR, la fusiona y espera el despliegue. Si hay exclusiones, usa `--omitir ID_DE_PAQUETE` por cada una. Si el catálogo ya está publicado, usa `./publicar --verificar`.
5. Verifica la conclusión de Pages y la validación de los dos índices públicos y todas las descargas. Devuelve los enlaces a la PR y al catálogo. Si el catálogo ya se fusionó y el despliegue falló, revisa el flujo `pages.yml` y reintenta el despliegue del commit firmado.

## Límites de publicación

- Usa solo proyectos públicos del propietario, con versiones estables y un APK válido por identificador. Comprueba el manifiesto y el certificado con `aapt` y `apksigner`. Una palabra como preview en el nombre del archivo no decide si es publicable.
- Conserva los APK originales y sus firmas. Rechaza depuración, paquetes ajenos, firmas distintas y códigos de versión iguales con contenido distinto. Revisa los identificadores compartidos entre móvil y reloj.
- La rama del robot solo propone `propuestas.json`. Si ya contiene trabajo firmado o cambios manuales, detente y examínalos. Nunca ejecutes código obtenido de la rama de propuestas.
- Mantén la configuración privada y el almacén original fuera del repositorio y de Actions. No imprimas ni subas claves o contraseñas. No cambies la huella para resolver un error.
- Para cambiar las herramientas ejecuta `python3 -B -m unittest discover -s tests`, revisa `git diff --check` y consulta [MANTENIMIENTO.md](MANTENIMIENTO.md).

## Variantes que comparten paquete

Las variantes Wear OS de Haul y Rumb usan el segundo índice firmado en `wear/`. El identificador de la propuesta es `wear:ID_DE_PAQUETE` y el identificador dentro del APK y de los índices se mantiene intacto. Compara los códigos de versión de reloj con su propio histórico. Después de desplegar ejecuta `./publicar --verificar` y comprueba las dos fuentes.
