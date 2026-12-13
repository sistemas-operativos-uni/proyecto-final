# Módulo 6: registro de implementaciones

## 2026-12-13 · Primera versión completa

- `py/autenticacion.py`: las contraseñas se guardan como PBKDF2-HMAC-SHA256 (120 000 iteraciones) con sal aleatoria de 16 bytes. La comparación usa `hmac.compare_digest`. Tres intentos fallidos seguidos bloquean la cuenta. Un usuario inexistente tarda lo mismo que uno real, para no revelar qué cuentas existen. Las cuentas de demostración son ficticias.
- `py/control_acceso.py`: control de acceso por roles (alumno, docente, secretaría, administrador) sobre boleta, padrón, notas y configuración. Un alumno solo puede leer su propia boleta. Cada decisión queda en una bitácora de auditoría.
- `py/cifrado.py`: cifrado simétrico con Fernet (AES-128-CBC + HMAC-SHA256), asimétrico con RSA-2048 OAEP y firma RSA-PSS SHA-256. El esquema híbrido cifra la boleta con una clave Fernet aleatoria y esa clave con la clave pública del alumno; la secretaría firma la boleta. Si alguien cambia un byte del texto cifrado, Fernet lo rechaza; si cambia los créditos, la firma deja de ser válida.
- `py/virtualizacion.py`: comparación de máquinas virtuales y contenedores para desplegar el simulador. Con 16 GB de RAM y 120 MB por instancia caben 14 VMs y 102 contenedores; arrancar 20 instancias toma 160 s con VMs y 5 s con contenedores. **Los costes por instancia son valores de referencia ilustrativos, no mediciones.** El precio del contenedor es un aislamiento menor: comparte el kernel del anfitrión.
- `py/adaptador.py`: `ModuloSeguridad` recorre las cuatro partes y falla si algún control no funciona (una contraseña errónea aceptada, una boleta alterada que pasa la firma).
