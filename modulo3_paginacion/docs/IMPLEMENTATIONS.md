# Módulo 3: registro de implementaciones

## 2026-10-08 · Primera versión (rama `feature/modulo3-paginacion`)

- `py/paginacion.py`: `dividir_direccion_logica` y `traducir_direccion`.
- `py/marcos.py`: `GestorMarcos`, marcos libres y ocupados.
- `py/reemplazo_fifo.py`, `py/reemplazo_lru.py`, `py/reemplazo_optimo.py`: selección de la víctima.
- `py/gestor_paginacion.py`: `GestorPaginacion` procesa cada referencia, cuenta los fallos y registra eventos.

## 2026-12-13 · Integración y comparación

- La rama se fusionó con `main` sin conflictos.
- `py/simulacion.py`: corre cada política paso a paso y guarda la foto de los marcos después de cada referencia; `comparar` usa la misma traza y los mismos marcos para las tres; `curva_fallos` repite la simulación con 1 a N marcos.
- `py/adaptador.py`: `ModuloPaginacion` lee `escenarios/accesos_cupos.csv` (o una cadena manual) y devuelve un `ModuleResult` con un evento por referencia y política.

### Resultados

| Traza | Marcos | FIFO | LRU | Óptimo |
| --- | --- | --- | --- | --- |
| `accesos_cupos.csv` (10 referencias) | 3 | 7 | 6 | 5 |
| Cadena clásica de Silberschatz (20 referencias) | 3 | 15 | 12 | 9 |
| `1 2 3 4 1 2 5 1 2 3 4 5` | 3 | 9 | 10 | 7 |
| `1 2 3 4 1 2 5 1 2 3 4 5` | 4 | 10 | 8 | 6 |

Lectura: Óptimo es la cota inferior porque conoce el futuro; no se puede implementar en un SO real, pero sirve para medir a los demás. LRU se acerca a Óptimo cuando la traza tiene localidad. La última cadena muestra la **anomalía de Belady**: con FIFO, pasar de 3 a 4 marcos aumenta los fallos de 9 a 10. LRU es un algoritmo de pila y no la sufre. Las pruebas `tests/test_simulacion_paginacion.py` verifican estas cifras.
