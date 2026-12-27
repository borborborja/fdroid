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

## Publicación

[apps.json](apps.json) identifica la versión, el archivo, su SHA-256 y su certificado de firma. Cada aplicación tiene una ficha en [metadata](metadata). El catálogo incluye una versión por aplicación. El responsable revisa y firma cada actualización en su equipo.

GitHub Actions descarga los APK aprobados, comprueba los hashes y publica el sitio en GitHub Pages. Si cambia un archivo o falla una descarga, se mantiene el último despliegue correcto. Los APK quedan fuera del historial de Git. La clave privada se conserva exclusivamente en el equipo que firma los índices.

Consulta [cómo actualizar o añadir una app](MANTENIMIENTO.md).
