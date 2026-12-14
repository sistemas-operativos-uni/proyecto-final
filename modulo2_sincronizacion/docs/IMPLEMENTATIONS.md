
## 2026-12-13 · Corrección y versión Python

- `c/lectores_escritores.c`: se restauró `#include <semaphore.h>` (estaba comentado en la línea 53). Compila con `-Wall -Wextra -Werror` y pasan las 49 pruebas de `tests/test_sincronizacion.py`. El `Makefile` ahora compila los dos programas (`make all`) y tiene `make demo`.
- `py/lectores_escritores.py`: el mismo protocolo que el programa en C (`cola_servicio`, `acceso_padron`, `mutex_lectores`) con `threading.Semaphore` y `threading.Lock`, para que la GUI funcione también en Windows. Con `sincronizar=False` los hilos entran sin protocolo y la traza registra las violaciones.
- `py/productor_consumidor.py`: buffer acotado con los semáforos `vacios` y `llenos` y un mutex. La traza guarda la ocupación después de cada operación.
- `py/carrera.py`: contador compartido en los modos `sin-sync`, `mutex`, `binario` y `contador`. La suma se hace en tres pasos (leer, ceder la CPU, escribir) para que la carrera aparezca también con el GIL.
- `py/adaptador.py`: `ModuloSincronizacion` devuelve un `ModuleResult`. Las corridas sin sincronización son demostraciones y no cuentan como error.

Resultado típico con 4 hilos y 200 iteraciones: `sin-sync` termina con alrededor de 200 de 800 incrementos (pierde unos 600); `mutex`, `binario` y `contador` terminan con 800. Con el orden `LLELEEL` y semáforos no hay violaciones y hasta dos lectores comparten el padrón; sin semáforos aparecen violaciones y se pierden matrículas.
