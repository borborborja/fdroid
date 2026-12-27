# Borja · Apps

[Ver las aplicaciones y añadir el catálogo a F-Droid](https://borborborja.github.io/fdroid/)

Escanea este código con el móvil o copia el [enlace de instalación](https://borborborja.github.io/fdroid/repo?fingerprint=D4D0019541D8043E98534A6CE28688BC205C8585EEDA401DCA66AA3DE4134D5D) en **F-Droid → Ajustes → Repositorios → +**. Comprueba la huella y pulsa **Añadir repositorio**.

<img src="site/qr.png" width="220" height="220" alt="Código QR de la fuente de F-Droid">

**Dirección**  
`https://borborborja.github.io/fdroid/repo`

**Huella SHA-256 de la clave del catálogo**

```
D4D0019541D8043E98534A6CE28688BC205C8585EEDA401DCA66AA3DE4134D5D
```

Esta fuente independiente distribuye los APK originales de versiones públicas seleccionadas de GitHub. Cada app conserva su firma. Para actualizar una instalación existente, Android necesita que coincidan el paquete y la firma. Los requisitos de procesador y de versión de Android pueden limitar las aplicaciones que ves en el móvil.

## Haul y Rumb en el reloj

Abre el [catálogo para Wear OS](https://borborborja.github.io/fdroid/wear/) para descargar los APK del reloj o copia el [enlace de instalación con huella](https://borborborja.github.io/fdroid/wear/repo?fingerprint=D4D0019541D8043E98534A6CE28688BC205C8585EEDA401DCA66AA3DE4134D5D) en un cliente compatible. Para el móvil conserva el catálogo principal. Cada fuente utiliza el mismo certificado y su propio índice, porque cada pareja de APK comparte identificador de Android.

<img src="site/wear/qr.png" width="210" height="210" alt="Código QR de la fuente para Wear OS">

## Publicar una actualización

Publica el APK firmado en GitHub Releases en el proyecto de la aplicación. La [revisión diaria](https://github.com/borborborja/fdroid/actions/workflows/revision.yml) reúne las novedades en [una sola PR](https://github.com/borborborja/fdroid/pulls). Puedes lanzar la revisión desde **Actions → Revisar aplicaciones → Run workflow**.

Después de revisar la propuesta, ejecuta en el equipo de firma, desde la raíz de este repositorio en main

```sh
./publicar
```

Comprueba la selección y escribe **PUBLICAR** para firmar, fusionar la PR y verificar el catálogo. Usa `./publicar --ensayo` para probar todo el proceso de firma en una copia temporal antes de decidir.

Los APK se descargan desde las publicaciones originales al desplegar el sitio. La clave que firma el índice se guarda en el equipo del propietario.

[Guía de mantenimiento](MANTENIMIENTO.md) · [Instrucciones para Codex](AGENTS.md)
