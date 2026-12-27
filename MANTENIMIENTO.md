# Mantenimiento del catálogo

Utiliza Python 3.11 o posterior con fdroidserver 2.4.6 y PyYAML, Android SDK con aapt y apksigner, JDK 17, curl y qrencode. Define ANDROID_HOME y añade las herramientas de compilación de Android al PATH.

1. Revisa la versión estable en el repositorio público de la aplicación. Descarga el APK de móvil y comprueba su SHA-256 con el publicado por GitHub. Utiliza `apksigner verify --print-certs archivo.apk` y `aapt dump badging archivo.apk` para cotejar la firma, el identificador, la versión y el estado de depuración.
2. En `apps.json` actualiza `tag`, `asset` y `sha256`. Conserva `signer` para las actualizaciones. Si añades un paquete nuevo, crea una ficha `metadata/ID.yml` y su icono `metadata/ID/en-US/icon.png`. Comprueba los permisos, el origen y la licencia antes de aprobarlo.
3. Ejecuta `python3 tools/sign.py` desde la raíz con el entorno de F-Droid activo. Revisa el resumen de versiones y los cambios con `git diff`. La actualización debe incrementar el código de versión de Android.
4. Confirma los archivos públicos y sube los cambios a main. Consulta [el despliegue de Pages](https://github.com/borborborja/fdroid/actions/workflows/pages.yml) y comprueba la actualización en F-Droid.

Guarda una copia privada y cifrada de la configuración y del almacén de firma. La misma clave mantiene la identidad del catálogo entre versiones. GitHub Pages admite hasta 1 GB por sitio. Revisa el tamaño al incorporar nuevas apps.
