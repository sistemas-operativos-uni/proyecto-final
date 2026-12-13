# Interfaz gráfica de SO-Sim

`python gui.py` abre una ventana con ocho pestañas. Cada una tiene los parámetros a la izquierda y los resultados a la derecha. Los errores de datos (un número mal escrito, un archivo que no existe) aparecen en la barra inferior en rojo y la aplicación sigue abierta.

| Pestaña | Qué se ve | Qué probar en la sustentación |
| --- | --- | --- |
| Inicio | Los siete módulos con su estado tras el recorrido integral | Pulsar «Ejecutar recorrido integral»: 7 de 7 completados |
| 1. Planificación | Gantt de FCFS, SJF, Prioridad y RR; tabla de tiempos medios; barras comparativas | Cambiar el quantum de RR y ver cómo suben los cambios de contexto; agregar un proceso corto y ver el efecto convoy en FCFS |
| 2. Sincronización | Línea de tiempo de lectores y escritores en la sección crítica; contador compartido en cuatro modos; ocupación del buffer | Desmarcar «Usar semáforos» con el orden `EELEL`: aparecen las ✖ de violación y el padrón queda dañado |
| 3. Paginación | Marcos paso a paso para FIFO, LRU y Óptimo; fallos por política; curva de fallos según marcos; traducción de direcciones | «Usar cadena de Belady»: FIFO tiene 9 fallos con 3 marcos y 10 con 4 |
| 4. Memoria contigua | Mapa de memoria de las tres estrategias en cada paso (deslizador), fragmentación interna y externa | Agregar una solicitud de 400 KB y ver qué estrategia la rechaza por fragmentación |
| 5. E/S y archivos | Línea de tiempo de CPU, dispositivo y DMA; CPU libre por técnica; buffering. Disco de bloques con archivos contiguos, enlazados e indexados | Leer `boleta_P002.txt` (enlazada) y ver el recorrido de punteros; cambiar a `alumno01` e intentar leerla: permiso denegado |
| 6. Seguridad | Login con bloqueo, hashes PBKDF2, matriz de roles y auditoría, cifrado Fernet, esquema híbrido RSA con firma, VM frente a contenedores | Tres contraseñas erróneas bloquean la cuenta; «Alterar 1 byte» muestra que el cambio se detecta |
| 7. Distribuidos | Diagrama de secuencia con mensajes perdidos y reintentos, resultado de cada operación, relojes de Lamport; procesos reales con sus PID | Subir la pérdida a 0.5 y ver más reintentos; «Ejecutar con procesos reales» muestra tres PID distintos |

## Notas técnicas

- Todo se dibuja con Tkinter (Canvas y ttk). No depende de matplotlib, así que funciona con una instalación mínima de Python.
- Cada gráfico se vuelve a dibujar cuando cambia el tamaño de la ventana.
- La simulación con procesos reales corre en un hilo aparte para que la ventana no se congele.
- `tests/test_gui.py` abre la ventana y ejecuta las acciones de todas las pestañas. Se omite si no hay pantalla; en Linux sin pantalla se corre con `xvfb-run`.
