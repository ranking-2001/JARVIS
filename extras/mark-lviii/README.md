# Código experimental conservado — variante de escritorio Mark LVIII

Estos dos módulos se desarrollaron para otra arquitectura de JARVIS, con un gestor de plugins y un HUD distintos de `JARVIS_LOCAL.pyw`. Se guardan como fuentes experimentales, no como componentes instalados de JARVIS 11. No se incluyen modelos, credenciales, configuraciones de equipos personales ni paquetes de terceros.

- `holo_desk_pro.py`: paneles de escritorio, cámara visible que se activa con su botón, gestos y consulta visual local a Ollama a petición.
- `vision_hud_pro.py`: detección de categorías de objetos y análisis visual local (requiere el detector YOLOX y contrato de plugin de la variante original).

No se ejecutan al abrir JARVIS 11. Su carga e integración requieren adaptar y probar las interfaces de esa variante; las comprobaciones de esta rama solo compilan los módulos. No se garantiza detección ni compatibilidad de hardware. Mantén controles y permisos de cámara, no grabes a otras personas sin autorización.

El Reactor Pro y el recorte del copiloto sí están portados al cliente de esta rama. El perfil, la instancia única y la activación de voz conservan las implementaciones existentes de JARVIS local.

Licencias y créditos: LICENSE y NOTICE.md de la raíz.
