# Publicación de Borja · Apps

Este repositorio reúne los APK originales de versiones estables públicas. Las aplicaciones se publican en GitHub Releases en sus proyectos. La dirección del catálogo y la identidad de su clave están fijadas en `catalog.yml` y `fingerprint.txt`.

## Al recibir «revisa F-Droid» o «prepara las actualizaciones»

1. Consulta la PR abierta de `bot/actualizaciones` a `main` y el último flujo `revision.yml` con GitHub CLI. Si hace falta un análisis nuevo, ejecuta `gh workflow run revision.yml` y sigue esa ejecución hasta su final. Conserva una única PR para todas las propuestas.
2. Lee el resumen de Actions y `propuestas.json` de la PR. Informa de aplicaciones nuevas, versiones, variantes y descartes. La PR es una propuesta de datos. No hagas merge desde la web de GitHub.
3. Para comprobarla sin publicar ejecuta `./publicar --ensayo` en la copia local limpia de main. Verifica los iconos, las fichas, las firmas, el código de versión, la arquitectura y el dispositivo. Para aplicaciones nuevas, coteja el certificado inicial con el proyecto de origen. La clave de neopen en el canal GitHub es histórica y pública. Comprueba el hash del APK de la publicación.
4. Si el usuario autoriza publicar, ejecuta `./publicar` en la máquina del propietario. Revisa la lista mostrada antes de confirmar con `PUBLICAR`. El comando firma el índice, sube el resultado a la misma PR, la fusiona y espera el despliegue. Si hay exclusiones, usa `--omitir ID_DE_PAQUETE` por cada una. Si el catálogo ya está publicado, usa `./publicar --verificar`.
5. Verifica la conclusión de Pages y los índices v1 y v2 del catálogo y todas las descargas. Devuelve los enlaces a la PR y al catálogo. Si el catálogo ya se fusionó y el despliegue falló, revisa el flujo `pages.yml` y reintenta el despliegue del commit firmado.

## Límites de publicación

- Usa solo proyectos públicos del propietario, con versiones estables y un APK válido por identificador y dispositivo. Comprueba el manifiesto y el certificado con `aapt` y `apksigner`. Una palabra como preview en el nombre del archivo no decide si es publicable.
- Conserva los APK originales y sus firmas. Rechaza depuración, paquetes ajenos, firmas distintas y códigos de versión iguales con contenido distinto para el mismo dispositivo. Revisa los identificadores compartidos entre móvil y reloj.
- La rama del robot solo propone `propuestas.json`. Si ya contiene trabajo firmado o cambios manuales, detente y examínalos. Nunca ejecutes código obtenido de la rama de propuestas.
- Mantén la configuración privada y el almacén original fuera del repositorio y de Actions. No imprimas ni subas claves o contraseñas. No cambies la huella para resolver un error.
- Para cambiar las herramientas ejecuta `python3 -B -m unittest discover -s tests`, revisa `git diff --check` y consulta [MANTENIMIENTO.md](MANTENIMIENTO.md).

## Variantes que comparten paquete

Haul y Rumb usan una ficha por aplicación en el catálogo principal. Guarda el registro del reloj bajo `wear` en el paquete correspondiente de `apps.json`. La propuesta del reloj usa `wear:ID_DE_PAQUETE`. Los APK y los índices mantienen el identificador de Android. Compara cada código con el histórico de su dispositivo y conserva la otra variante. Después del despliegue, ejecuta `./publicar --verificar` y comprueba que las dos descargas aparecen como estables en v1 y v2.
