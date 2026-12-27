# Mantener el catálogo

## Uso diario

Cada día a las **05:17 UTC** GitHub Actions revisa los repositorios públicos de la cuenta. En la España peninsular son las 06:17 en invierno y las 07:17 en verano. GitHub puede retrasar la ejecución. También puedes pulsar [Run workflow](https://github.com/borborborja/fdroid/actions/workflows/revision.yml) en la rama main.

En cada proyecto se consulta la última publicación estable marcada por GitHub. Se comprueban los archivos APK adjuntos, incluidas las variantes de distintas plataformas. Los borradores, las versiones preliminares, los paquetes de depuración y las aplicaciones privadas quedan fuera. Cuando falta un archivo instalable se conserva la versión ya publicada. La revisión de una publicación nueva detecta los archivos por su contenido y verifica el SHA-256 de GitHub, la firma y el manifiesto.

Las aplicaciones registradas deben conservar el identificador, la firma y el dispositivo, además de aumentar el código de versión. Las variantes de reloj con el mismo identificador que la app móvil requieren revisión manual. Cada variante con identificador independiente tiene su propia ficha. Los conflictos quedan en el resumen de Actions.

## Una PR y un comando

La rama reservada `bot/actualizaciones` agrupa todas las aplicaciones pendientes en `propuestas.json`. El flujo reutiliza la PR abierta, evita cambios idénticos y conserva las ediciones firmadas. Si no hay propuestas, no crea una PR. La rama puede actualizarse cuando aparezcan nuevas versiones. Revisa el resumen que muestra tu terminal antes de aprobar.

**Deja la PR abierta para el comando local.** El botón de fusión en GitHub integraría la propuesta todavía sin firmar. En este equipo abre una terminal en la raíz de la copia local de fdroid y ejecuta

```sh
./publicar
```

El comando pide escribir `PUBLICAR`. Descarga otra vez los APK propuestos, valida sus hashes, certificados y versiones, y prepara las fichas nuevas con el icono del proyecto o el del catálogo. Genera índices firmados en una copia temporal de main. Si la PR cambia durante el proceso, se detiene antes de fusionarla. Al confirmar, sube los archivos firmados a la PR, la fusiona, actualiza la copia local y espera a que Pages publique y verifique las descargas.

- `./publicar --ensayo` ejecuta la firma y la comprobación en una copia temporal. Descarta los índices resultantes.
- `./publicar --omitir org.ejemplo.app` deja ese paquete fuera de la publicación actual. Se puede repetir la opción. La revisión siguiente puede volver a proponerlo.
- `./publicar --verificar` verifica los dos índices remotos y descarga todos los iconos y APK para cotejar sus SHA-256.
- `python3 tools/review.py` consulta las versiones públicas desde local con GitHub CLI, en modo de solo lectura.

Para nuevas aplicaciones, revisa especialmente el origen y la primera huella de firma. Las fichas se generan con el título, la licencia, la descripción y el icono disponibles en el proyecto. Puedes ajustar el texto en `metadata/` en una revisión de mantenimiento independiente.

## Operación y recuperación

La revisión usa dos trabajos separados. El que examina los APK tiene acceso de lectura. El que mantiene la PR solo recibe datos JSON y necesita permisos de escritura en el contenido y las pull requests del catálogo. En este repositorio está activada la opción de GitHub para que los flujos puedan crear PR. El flujo deja la aprobación y la firma al propietario.

La clave y la configuración local viven en `~/.local/share/fdroid/borborborja/`. Conserva una copia privada y cifrada del almacén original y de `config.yml` con permisos 600. El archivo opcional `entorno` fija las rutas de las herramientas locales. La carpeta `cache/` solo contiene copias de los APK públicos. Si cambias de equipo, restaura la misma clave, la configuración privada y las rutas del SDK. El cliente identifica el catálogo mediante la huella original.

El comando necesita Bash, Git, GitHub CLI autenticado con permisos de escritura, JDK 17, Android SDK con Build Tools 34.0.0, curl, qrencode y Python 3.11 o posterior con las dependencias de `requirements.txt`. Desde un clon nuevo define ANDROID_HOME y JAVA_HOME, añade el JDK al PATH y configura el entorno con `python3 -m venv .venv` y `.venv/bin/pip install -r requirements.txt`.

Si falla una descarga durante el despliegue, Pages conserva la última versión correcta. Consulta [las ejecuciones de Pages](https://github.com/borborborja/fdroid/actions/workflows/pages.yml), corrige el problema y reintenta la ejecución. Si la PR ya contiene los índices firmados tras un fallo de fusión, comprueba los archivos y el commit aprobado antes de completar la fusión. Las altas con varias variantes ambiguas se mantienen en revisión manual.

GitHub puede suspender los flujos programados de repositorios públicos que acumulen 60 días sin actividad. Si ocurre, reactiva el flujo en Actions y lanza una revisión manual. Comprueba también el tamaño del sitio al añadir apps. GitHub Pages admite hasta 1 GB.

## Variantes de reloj con el mismo identificador que el móvil

Haul y Rumb comparten paquete y certificado entre móvil y reloj. Para que las actualizaciones lleguen al dispositivo adecuado, cada versión de reloj tiene su propio registro en `wear/apps.json` y su índice en `site/wear/repo/`. El catálogo principal continúa usando `apps.json` y `site/repo/`. Activa la fuente correspondiente al dispositivo. La web de Wear OS incluye el QR y enlaces de descarga a las publicaciones originales.

La revisión agrupa los cambios de ambos catálogos en una sola PR. Usa `./publicar` y elige las aplicaciones que quieres publicar. El prefijo `wear:` solo identifica la variante de reloj dentro de la PR. Para omitirla usa `--omitir wear:ID_DE_PAQUETE`. Al firmar se comprueban el identificador original, el certificado del APK, el requisito de reloj en el manifiesto y el código anterior de esa misma variante. Para tareas manuales del índice de relojes usa `python3 tools/sign.py --wear`. La revisión de nuevas versiones se realiza con `python3 tools/review.py` y `./publicar --verificar` comprueba ambas fuentes.

Para incorporar otro reloj que comparta identificador con el móvil, registra su publicación en `wear/apps.json`, indica `device: Wear OS`, prepara la ficha y el icono en `wear/metadata/` y firma el índice de reloj antes de subirlo. Las variantes con paquete distinto ya se pueden proponer como aplicaciones independientes.
