# Mantener el catálogo

## Uso diario

Cada día a las **05:17 UTC** GitHub Actions revisa los repositorios públicos de la cuenta. En la España peninsular son las 06:17 en invierno y las 07:17 en verano. GitHub puede retrasar la ejecución. También puedes pulsar [Run workflow](https://github.com/borborborja/fdroid/actions/workflows/revision.yml) en la rama main.

En cada proyecto se consulta la última publicación estable marcada por GitHub. Se comprueban los archivos APK adjuntos, incluidas las variantes de distintas plataformas. Los borradores, las versiones preliminares, los paquetes de depuración y las aplicaciones privadas quedan fuera. Cuando falta un archivo instalable se conserva la versión ya publicada. La revisión de una publicación nueva detecta los archivos por su contenido y verifica el SHA-256 de GitHub, la firma y el manifiesto.

Las aplicaciones registradas deben conservar el identificador, la firma y el dispositivo, además de aumentar el código de versión. Las variantes de reloj con el mismo identificador que la app móvil se revisan por separado bajo la misma ficha. El alta inicial de una pareja de APK requiere revisión manual. Cada variante con identificador independiente tiene su propia ficha. Los conflictos quedan en el resumen de Actions.

## Una PR y un comando

La rama reservada `bot/actualizaciones` agrupa todas las aplicaciones pendientes en `propuestas.json`. El flujo reutiliza la PR abierta, evita cambios idénticos y conserva las ediciones firmadas. Si no hay propuestas, no crea una PR. La rama puede actualizarse cuando aparezcan nuevas versiones. Revisa el resumen que muestra tu terminal antes de aprobar.

**Deja la PR abierta para el comando local.** El botón de fusión en GitHub integraría la propuesta todavía sin firmar. En este equipo abre una terminal en la raíz de la copia local de fdroid y ejecuta

```sh
./publicar
```

El comando pide escribir `PUBLICAR`. Descarga otra vez los APK propuestos, valida sus hashes, certificados y versiones, y prepara las fichas nuevas con el icono del proyecto o el del catálogo. Genera índices firmados en una copia temporal de main. Si la PR cambia durante el proceso, se detiene antes de fusionarla. Al confirmar, sube los archivos firmados a la PR, la fusiona, actualiza la copia local y espera a que Pages publique y verifique las descargas.

- `./publicar --ensayo` ejecuta la firma y la comprobación en una copia temporal. Descarta los índices resultantes.
- `./publicar --omitir org.ejemplo.app` deja ese paquete fuera de la publicación actual. Se puede repetir la opción. La revisión siguiente puede volver a proponerlo.
- `./publicar --verificar` valida los índices v1 y v2 de la fuente y descarga todos los iconos y APK para cotejar sus SHA-256.
- `python3 tools/review.py` consulta las versiones públicas desde local con GitHub CLI, en modo de solo lectura.

Para nuevas aplicaciones, revisa especialmente el origen y la primera huella de firma. Las fichas se generan con el título, la licencia, la descripción y el icono disponibles en el proyecto. Puedes ajustar el texto en `metadata/` en una revisión de mantenimiento independiente.

### Mica Pocket

La beta [Mica Pocket 0.9.0-rc15.20](https://github.com/borborborja/micaOS/releases/tag/pocket-v0.9.0-rc15.20) se publica en la única ficha de micaOS. El código 36 actualiza los códigos 16 a 35 con la misma firma de `cat.micaos.android`. Pocket incluye el firmware **beta 20** para la Waveshare 1.75C de 32 MB. En «Notes» y «Rellotge → Assistent i veu» se pueden seleccionar uno o dos idiomas. Para elegirlos en el reloj hay que actualizar también su firmware. El modelo Whisper de 190 MB es opcional, se descarga en el teléfono y se comprueba antes de abrirlo. Las betas 8 a 19 admiten la actualización desde Pocket por Bluetooth o por la conexión Wi-Fi local si está disponible. Si el reloj tiene la beta 7 o una anterior, requiere una actualización inicial por USB. La actualización USB habitual conserva los datos y el formateo requiere una confirmación aparte. La primera RC15 usaba `cat.micaos.pocket` y otro certificado. Para migrar desde aquella edición, exporta los datos que solo tengas en el móvil antes de desinstalar Mica.

Solo el SHA-256 aprobado del nuevo paquete se publica como Beta. Mientras no haya versión estable, `CurrentVersionCode` vale 0. El índice v2 indica el canal y el resumen traducido identifica la beta también en v1. Para las siguientes actualizaciones conserva el certificado de este paquete y aumenta el código de versión. La excepción caduca al cambiar el APK y la revisión diaria sigue buscando versiones estables.

### Negative Vibes

El APK firmado y su suma SHA-256 se publican en [Releases del catálogo](https://github.com/borborborja/fdroid/releases?q=negative-vibes) con etiquetas `negative-vibes-vX.Y.Z`. Para actualizarlo, comprueba el identificador `io.github.borborborja.negativevibes`, el certificado y el incremento del código de versión. Deja la publicación como la más reciente para que la detecte la revisión diaria.

Al dar de alta una aplicación, el publicador conserva su ficha si ya existe en `metadata/` de main. La firma debe coincidir con `AllowedAPKSigningKeys`. El sitio utiliza el resumen en castellano cuando está disponible y ofrece la descarga del APK cuando la ficha carece de enlace al código.

### facet.news

El APK estable de `news.facet.app` y su suma SHA-256 se publican en las [releases del catálogo](https://github.com/borborborja/fdroid/releases?q=facet-news) con la etiqueta `facet-news-vX.Y.Z`. Conserva el APK original y su firma. Marca la publicación como más reciente hasta que la revisión haya preparado su propuesta y se haya firmado el catálogo.

El catálogo ya distribuye varios paquetes de móvil. Para el alta inicial de facet.news, la revisión y el publicador cotejan la versión 1.0.0, código 7, con la huella exacta del APK y el certificado aprobados en `tools/review.py`. La ficha de `metadata/news.facet.app.yml` fija el mismo certificado. Una vez dado de alta, se aplica la comprobación habitual contra el historial firmado. Para actualizarlo conserva la firma y aumenta el código de versión.

## Operación y recuperación

La revisión usa dos trabajos separados. El que examina los APK tiene acceso de lectura. El que mantiene la PR solo recibe datos JSON y necesita permisos de escritura en el contenido y las pull requests del catálogo. En este repositorio está activada la opción de GitHub para que los flujos puedan crear PR. El flujo deja la aprobación y la firma al propietario.

La clave y la configuración local viven en `~/.local/share/fdroid/borborborja/`. Conserva una copia privada y cifrada del almacén original y de `config.yml` con permisos 600. El archivo opcional `entorno` fija las rutas de las herramientas locales. La carpeta `cache/` solo contiene copias de los APK públicos. Si cambias de equipo, restaura la misma clave, la configuración privada y las rutas del SDK. El cliente identifica el catálogo mediante la huella original.

El comando necesita Bash, Git, GitHub CLI autenticado con permisos de escritura, JDK 17, Android SDK con Build Tools 34.0.0, curl, qrencode y Python 3.11 o posterior con las dependencias de `requirements.txt`. Desde un clon nuevo define ANDROID_HOME y JAVA_HOME, añade el JDK al PATH y configura el entorno con `python3 -m venv .venv` y `.venv/bin/pip install -r requirements.txt`.

Si falla una descarga durante el despliegue, Pages conserva la última versión correcta. Consulta [las ejecuciones de Pages](https://github.com/borborborja/fdroid/actions/workflows/pages.yml), corrige el problema y reintenta la ejecución. Si la PR ya contiene los índices firmados tras un fallo de fusión, comprueba los archivos y el commit aprobado antes de completar la fusión. Las altas con varias variantes ambiguas se mantienen en revisión manual.

GitHub puede suspender los flujos programados de repositorios públicos que acumulen 60 días sin actividad. Si ocurre, reactiva el flujo en Actions y lanza una revisión manual. Comprueba también el tamaño del sitio al añadir apps. GitHub Pages admite hasta 1 GB.

## Variantes de reloj con el mismo identificador que el móvil

Haul y Rumb mantienen un único paquete por aplicación para conservar la sincronización entre el móvil y el reloj. Cada entrada de `apps.json` contiene la publicación de móvil y un objeto opcional `wear` con los datos del APK para Wear OS. Para el reloj se exigen el mismo proyecto y certificado, un SHA-256 propio y la función obligatoria `android.hardware.type.watch`. Las apps de reloj con identificador independiente, como NexoDroid, siguen usando un registro normal.

La revisión agrupa los cambios en una sola PR. Puedes omitir solo el reloj con `./publicar --omitir wear:ID_DE_PAQUETE` o solo el móvil con `./publicar --omitir ID_DE_PAQUETE`. El publicador compara las versiones con la variante que corresponda en el índice firmado. Actualizar una conserva la otra.

El índice v2 identifica cada versión por el SHA-256 del archivo. Los nombres `PAQUETE_CODIGO.apk` y `PAQUETE_CODIGO_wear.apk` distinguen las descargas aunque coincidan los códigos. La ficha usa el mayor código estable de ambas variantes como `CurrentVersionCode` para que ninguna quede marcada como beta. El índice XML antiguo solo registra un APK por código. Conviene asignar códigos distintos a las próximas versiones para favorecer la compatibilidad con clientes antiguos.

Para registrar una pareja nueva, comprueba los APK de GitHub, añade el registro `wear` dentro del paquete de móvil y conserva una sola ficha en `metadata/`. Ejecuta `python3 -B tools/sign.py` en el entorno de firma del propietario. Comprueba los dos archivos en los índices v1 y v2, las descargas en la web y la selección por dispositivo. Después de desplegar, ejecuta `./publicar --verificar`.
