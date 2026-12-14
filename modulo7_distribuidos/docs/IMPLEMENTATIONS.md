# Módulo 7: registro de implementaciones

## 2026-12-13 · Primera versión completa

- `py/mensajes.py`: `Mensaje` con origen, destino, tipo (solicitud, respuesta, aviso), operación, contenido y marca de Lamport. Se serializa a JSON.
- `py/nodo.py`:
  - `Nodo`: una facultad dueña de algunos cursos. Ofrece los procedimientos remotos `consultar_cupos`, `reservar_cupo` y `ping`.
  - `Red`: red simulada y reproducible (semilla fija). Cada envío tarda una latencia y puede perderse; el emisor reintenta tras un tiempo de espera, hasta 5 veces. Las RPC son síncronas.
  - Relojes de Lamport: al enviar, `reloj += 1`; al recibir, `reloj = max(local, recibido) + 1`.
  - `Coordinador`: exclusión mutua centralizada. Concede el permiso a un nodo a la vez y encola a los demás.
  - `escenario_facultades`: FIIS, FC y FIEE consultan y reservan cupos entre sí; dos facultades compiten por el último cupo de MAT201 y el coordinador garantiza que solo una lo obtiene; al final FIIS difunde el cierre.
- `py/procesos_reales.py`: un servidor y un cliente en **procesos reales del SO** (`multiprocessing`, arranque `spawn`), cada uno con su PID y su memoria, comunicados solo por colas. Funciona en Windows, Linux y macOS.
- `py/adaptador.py`: `ModuloDistribuidos` devuelve la línea de tiempo de la red como eventos.

Con pérdida 0,2 y semilla 7: 31 envíos, 11 perdidos y 11 reintentos; todas las operaciones terminan; el último cupo de MAT201 lo obtiene FIIS y FIEE recibe «sin cupos». Las pruebas verifican que la misma semilla produce la misma línea de tiempo y que los tres procesos tienen PID distintos.
