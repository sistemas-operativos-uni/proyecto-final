# Arquitectura de SO-Sim

## Estilo

SO-Sim es un simulador modular con dos puertas de entrada: la línea de comandos (`main.py`) y una interfaz gráfica de escritorio en Tkinter (`gui.py`). El equipo mantiene los módulos en un solo repositorio y separa cada mecanismo por responsabilidad. No introduce microservicios, base de datos ni una interfaz web porque el caso se resuelve con escenarios locales reproducibles.

## Capas y dependencias

`main.py` y `gui.py` son los puntos de entrada y delegan la ejecución en `orquestador.py`. El orquestador cargará configuración y escenarios mediante `core/`, invocará módulos y combinará resultados. `core/` contiene modelos neutrales y contratos; no importa implementaciones de módulos. Cada módulo importa contratos de `core/` y mantiene sus algoritmos dentro de su propia carpeta. Ningún módulo importa otro módulo. `tests/` puede importar componentes públicos, pero el código de producción no importa pruebas.

Dirección permitida:

```text
main.py, gui.py (interfaz/) -> orquestador.py -> core y módulos
módulos -> contratos y modelos de core
core -X-> módulos concretos
módulo A -X-> módulo B
```

## Contrato de ejecución

Antes de implementar, el equipo define `SimulationConfig` y `ModuleResult` en `core/modelos.py`. Cada módulo recibe una configuración validada y devuelve un resultado con estado, eventos, métricas y errores recuperables. Los módulos no usan texto impreso como canal de comunicación; la CLI presenta el resultado y las pruebas inspeccionan sus campos.

Los eventos registran instante lógico, módulo, entidad, acción y datos específicos. El núcleo ordena y reúne eventos. Las métricas propias, como fallos de página o fragmentación, se calculan en su módulo; `core/metricas.py` reúne métricas transversales y prepara exportaciones.

## Límites de los módulos

### Módulo 1 Procesos hilos y planificación

Renato implementa creación de procesos POSIX, un ejemplo de hilos y FCFS, SJF, Round Robin y prioridad. El módulo calcula tiempos de espera, retorno y respuesta usando los mismos procesos de entrada.

### Módulo 2 Sincronización de procesos

Kike implementa lectores-escritores y ejemplos de semáforos y mutex en C. Las trazas permiten reconstruir el acceso al padrón y comprobar exclusión mutua.

### Módulo 3 Paginación

Gabriel implementa traducción de direcciones lógicas, tabla de páginas, marcos, fallos de página y reemplazo FIFO, LRU y Óptimo. Cada política consume la misma traza. El módulo no realiza asignación contigua.

### Módulo 4 Gestión de memoria

Adán implementa bloques contiguos, asignación por primer, mejor y peor ajuste, liberación, mapa de bloques y fragmentación interna y externa. Este modelo se mantiene separado del mapa de páginas del Módulo 3.

### Módulo 5 Entrada salida y sistema de archivos

Simula sondeo, interrupciones y DMA con una línea de tiempo por actor, compara el buffering, implementa un sistema de archivos de bloques con asignación contigua, enlazada e indexada y permisos `rwx`, y demuestra E/S POSIX en C (`open`, `write`, `fstat`, `lseek`, `read`).

### Módulo 6 Seguridad

Implementa autenticación con PBKDF2 y bloqueo, autorización por rol con auditoría, cifrado híbrido (Fernet + RSA) con firma de boletas simuladas y la comparación de máquinas virtuales y contenedores. No guarda secretos ni credenciales reales.

### Módulo 7 Sistemas distribuidos

Simula nodos de facultades que coordinan cupos por RPC sobre una red con pérdidas y reintentos, con relojes de Lamport y exclusión mutua centralizada. También intercambia mensajes entre procesos reales del SO.

## Escenarios y resultados

`escenarios/` contiene entradas CSV pequeñas, grandes, secuencias de acceso y solicitudes de memoria. Las filas son datos sintéticos. El simulador no procesa información personal real. `resultados/` almacena CSV, JSON, trazas y gráficos generados; `.gitignore` excluye esos productos salvo los archivos de control.

## Criterios de integración

- Todos los módulos aceptan entradas validadas y devuelven resultados estructurados.
- Paginación y asignación contigua usan estados distintos y exponen métricas propias.
- Las comparaciones de algoritmos usan exactamente el mismo escenario.
- Un fallo recuperable de un módulo queda registrado y no se convierte en una salida silenciosa.
- La ejecución integral conserva eventos suficientes para explicar las métricas.

## Interfaz gráfica

`interfaz/` contiene una pestaña por módulo (`pestana_*.py`) y piezas comunes (`comun.py`: tablas, formularios y gráficos dibujados en Canvas). Las pestañas llaman a las funciones públicas de cada módulo y nunca al revés: ningún módulo importa la GUI. Los errores de datos se muestran en la barra de estado. El detalle está en [`gui.md`](gui.md).
