# Mantenimiento del catálogo

Utiliza Python 3.11 o posterior con fdroidserver 2.4.6 y PyYAML, Android SDK con aapt y apksigner, JDK 17, curl y qrencode. Define ANDROID_HOME y añade las herramientas de compilación de Android al PATH.

1. Revisa la versión estable en el repositorio público de la aplicación. Descarga el APK de móvil y comprueba su SHA-256 con el publicado por GitHub. Utiliza `apksigner verify --print-certs archivo.apk` y `aapt dump badging archivo.apk` para cotejar la firma, el identificador, la versión y el estado de depuración.
2. En `apps.json` actualiza `tag`, `asset` y `sha256`. Conserva `signer` para las actualizaciones. Si añades un paquete nuevo, crea una ficha `metadata/ID.yml` y su icono `metadata/ID/en-US/icon.png`. Comprueba los permisos, el origen y la licencia antes de aprobarlo.
3. Ejecuta `python3 tools/sign.py` desde la raíz con el entorno de F-Droid activo. Revisa el resumen de versiones y los cambios con `git diff`. La actualización debe incrementar el código de versión de Android.
4. Confirma los archivos públicos y sube los cambios a main. Consulta [el despliegue de Pages](https://github.com/borborborja/fdroid/actions/workflows/pages.yml) y comprueba la actualización en F-Droid.

Guarda una copia privada y cifrada de la configuración y del almacén de firma. La misma clave mantiene la identidad del catálogo entre versiones. GitHub Pages admite hasta 1 GB por sitio. Revisa el tamaño al incorporar nuevas apps.

## Comprobar nuevas versiones

Con GitHub CLI autenticado, ejecuta `python3 tools/review.py`. Verás las nuevas versiones estables y los APK disponibles de los proyectos registrados y de los repositorios públicos de la cuenta que todavía faltan. Para decidir si una variante es instalable, revisa su firma y el manifiesto, incluso si se llama `preview`. La revisión es de solo lectura. Por ejemplo, Grabadora conserva la versión 1.3.0 porque su versión 1.3.1 incluye un APK de depuración.

El comando de firma busca `config.yml` y el almacén original fuera de Git en `~/.local/share/fdroid/borborborja/`. La carpeta `cache/` solo contiene copias de los APK públicos. Instala las dependencias con `python3 -m pip install -r requirements.txt` en un entorno virtual y añade `apksigner` y `aapt` al PATH.

Después del despliegue, comprueba los índices v1 y v2 con `python3 tools/verify.py`. La verificación descarga los iconos y todos los APK del sitio para cotejar sus sumas con el índice firmado.
