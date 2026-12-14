# Módulo 5: registro de implementaciones

## 2026-12-13 · Primera versión completa

### Técnicas de E/S (`py/entrada_salida.py`)

Simula la lectura de N palabras desde un dispositivo lento con tres técnicas. Cada una produce tramos por actor (CPU, dispositivo, DMA) y métricas. Los costes son unidades simuladas.

| Técnica (8 palabras, dispositivo 4, ISR 2, DMA 3) | Tiempo total | CPU ocupada en E/S | CPU libre | Interrupciones |
| --- | --- | --- | --- | --- |
| Sondeo | 40 | 40 | 0 % | 0 (32 consultas) |
| Interrupciones | 48 | 16 | 66,67 % | 8 |
| DMA | 45 | 5 | 88,89 % | 1 |

El sondeo termina antes, pero deja la CPU ocupada todo el tiempo en espera activa. Las interrupciones liberan la CPU a cambio de una ISR por palabra. El DMA libera casi toda la CPU con una sola interrupción al final.

Buffering (6 bloques, lectura 4, proceso 3): sin buffer 42, buffer simple 28, doble buffer 27 unidades.

### Sistema de archivos (`py/sistema_archivos.py`, `py/permisos.py`)

- Disco de bloques; directorio con método, bloques, tamaño, dueño, grupo y permisos de cada archivo.
- Asignación **contigua** (primer hueco suficiente), **enlazada** (punteros entre bloques) e **indexada** (bloque índice).
- Coste de acceso directo al bloque lógico k: contigua 1, enlazada k+1, indexada 2.
- Permisos `rwx` de propietario, grupo y otros; `root` pasa todas las comprobaciones; `chmod` solo para el propietario.
- La demostración del adaptador crea tres boletas, niega dos accesos a un alumno y, tras borrar un archivo, rechaza un archivo contiguo grande por fragmentación externa (54,17 %) aunque hay bloques libres suficientes.

### E/S POSIX en C (`c/operaciones_io.c`)

`open` con permisos 0640, `write` de registros de ancho fijo, `fstat`, `lseek` + `read` para leer el registro del medio, y copia del archivo con buffers de 1, 64 y 4096 bytes. Con 200 registros (6400 bytes), el buffer de 1 byte hace 6401 llamadas a `read`; el de 4096, solo 3. Compila con `-Wall -Wextra -Wpedantic -Werror` y con AddressSanitizer.
