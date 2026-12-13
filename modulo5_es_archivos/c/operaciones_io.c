/*
 * SO-Sim - Modulo 5: Entrada/salida y sistema de archivos
 * Archivo: modulo5_es_archivos/c/operaciones_io.c
 *
 * Operaciones POSIX de E/S sobre el registro simulado de matricula:
 *
 *   1. open(O_CREAT|O_TRUNC) con permisos 0640 y write de N registros.
 *   2. fstat para mostrar tamano y permisos reales del archivo.
 *   3. lseek + read para leer un registro intermedio (acceso directo).
 *   4. Comparacion de tamanos de buffer: copia el archivo con buffers de
 *      1, 64 y 4096 bytes y cuenta las llamadas al sistema read/write.
 *      Un buffer pequeno multiplica las llamadas y el tiempo.
 *   5. close y unlink de los temporales.
 *
 * Compilar:
 *   gcc -std=c11 -Wall -Wextra -O2 -o operaciones_io operaciones_io.c
 *
 * Uso:
 *   ./operaciones_io                       (200 registros en /tmp)
 *   ./operaciones_io --registros 500 --dir /tmp
 *
 * Salida (stdout, CSV): instante,modulo,entidad,accion,datos
 * Codigos de salida: 0 correcto, 1 error de E/S, 2 uso invalido.
 */

#define _POSIX_C_SOURCE 200809L

#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <time.h>
#include <unistd.h>

#define TAM_REGISTRO 32
#define MAX_REGISTROS 100000L

static long secuencia = 0;

static void evento(const char *entidad, const char *accion, const char *datos)
{
    printf("%ld,entrada_salida,%s,%s,%s\n", ++secuencia, entidad, accion, datos);
}

static double ahora_ms(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return (double)t.tv_sec * 1000.0 + (double)t.tv_nsec / 1e6;
}

static int fallo(const char *que, const char *ruta)
{
    fprintf(stderr, "error: %s %s: %s\n", que, ruta, strerror(errno));
    return 1;
}

/* write() puede escribir menos de lo pedido; se repite hasta completar. */
static int escribir_todo(int fd, const char *buf, size_t n, long *llamadas)
{
    size_t hecho = 0;
    while (hecho < n) {
        ssize_t r = write(fd, buf + hecho, n - hecho);
        (*llamadas)++;
        if (r < 0) {
            if (errno == EINTR)
                continue;
            return -1;
        }
        hecho += (size_t)r;
    }
    return 0;
}

static int copiar(const char *origen, const char *destino, size_t tam_buffer, long *lecturas, long *escrituras)
{
    char *buf = malloc(tam_buffer);
    if (buf == NULL)
        return -1;
    int in = open(origen, O_RDONLY);
    if (in < 0) {
        free(buf);
        return -1;
    }
    int out = open(destino, O_WRONLY | O_CREAT | O_TRUNC, 0600);
    if (out < 0) {
        close(in);
        free(buf);
        return -1;
    }
    int estado = 0;
    for (;;) {
        ssize_t r = read(in, buf, tam_buffer);
        (*lecturas)++;
        if (r < 0) {
            if (errno == EINTR)
                continue;
            estado = -1;
            break;
        }
        if (r == 0)
            break;
        if (escribir_todo(out, buf, (size_t)r, escrituras) < 0) {
            estado = -1;
            break;
        }
    }
    close(in);
    if (close(out) < 0)
        estado = -1;
    free(buf);
    return estado;
}

static void uso(const char *prog)
{
    fprintf(stderr, "uso: %s [--registros N] [--dir DIRECTORIO]\n", prog);
}

int main(int argc, char **argv)
{
    long registros = 200;
    const char *dir = "/tmp";

    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--registros") == 0 && i + 1 < argc) {
            char *fin = NULL;
            errno = 0;
            registros = strtol(argv[++i], &fin, 10);
            if (errno != 0 || fin == argv[i] || *fin != '\0' || registros < 1 || registros > MAX_REGISTROS) {
                fprintf(stderr, "--registros debe estar entre 1 y %ld\n", MAX_REGISTROS);
                return 2;
            }
        } else if (strcmp(argv[i], "--dir") == 0 && i + 1 < argc) {
            dir = argv[++i];
        } else {
            uso(argv[0]);
            return 2;
        }
    }

    char ruta[512], copia_ruta[600], datos[256];
    int largo = snprintf(ruta, sizeof ruta, "%s/registro_matricula_%ld.dat", dir, (long)getpid());
    if (largo < 0 || (size_t)largo >= sizeof ruta) {
        fprintf(stderr, "--dir es demasiado largo\n");
        return 2;
    }
    snprintf(copia_ruta, sizeof copia_ruta, "%s.copia", ruta);

    printf("instante,modulo,entidad,accion,datos\n");

    /* 1. Crear y escribir. */
    int fd = open(ruta, O_WRONLY | O_CREAT | O_TRUNC, 0640);
    if (fd < 0)
        return fallo("open", ruta);
    long llamadas_escritura = 0;
    char registro[64];
    for (long i = 0; i < registros; i++) {
        /* Registro de ancho fijo (TAM_REGISTRO bytes, con espacios y salto de
         * linea al final): permite calcular la posicion de cualquiera. */
        int n = snprintf(registro, sizeof registro, "P%06ld,SO101,matriculado", i + 1);
        if (n < 0 || n >= TAM_REGISTRO)
            n = TAM_REGISTRO - 1;
        memset(registro + n, ' ', (size_t)(TAM_REGISTRO - 1 - n));
        registro[TAM_REGISTRO - 1] = '\n';
        if (escribir_todo(fd, registro, TAM_REGISTRO, &llamadas_escritura) < 0) {
            close(fd);
            unlink(ruta);
            return fallo("write", ruta);
        }
    }
    if (close(fd) < 0)
        return fallo("close", ruta);
    snprintf(datos, sizeof datos, "registros=%ld;bytes=%ld;llamadas_write=%ld", registros,
             registros * TAM_REGISTRO, llamadas_escritura);
    evento("registro", "escritura", datos);

    /* 2. fstat. */
    fd = open(ruta, O_RDONLY);
    if (fd < 0)
        return fallo("open", ruta);
    struct stat info;
    if (fstat(fd, &info) < 0) {
        close(fd);
        return fallo("fstat", ruta);
    }
    snprintf(datos, sizeof datos, "tamano=%lld;permisos=%03o", (long long)info.st_size,
             (unsigned)(info.st_mode & 0777));
    evento("registro", "fstat", datos);

    /* 3. Acceso directo con lseek: el registro del medio. */
    long objetivo = registros / 2;
    off_t posicion = (off_t)objetivo * TAM_REGISTRO;
    if (lseek(fd, posicion, SEEK_SET) == (off_t)-1) {
        close(fd);
        return fallo("lseek", ruta);
    }
    char leido[TAM_REGISTRO + 1] = {0};
    ssize_t r = read(fd, leido, TAM_REGISTRO);
    close(fd);
    if (r != TAM_REGISTRO)
        return fallo("read", ruta);
    leido[strcspn(leido, ",")] = '\0';
    snprintf(datos, sizeof datos, "registro=%ld;offset=%lld;id=%s", objetivo + 1, (long long)posicion, leido);
    evento("registro", "lectura_directa", datos);

    /* 4. Copias con distintos tamanos de buffer. */
    const size_t buffers[] = {1, 64, 4096};
    for (size_t k = 0; k < sizeof buffers / sizeof buffers[0]; k++) {
        long lecturas = 0, escrituras = 0;
        double t0 = ahora_ms();
        if (copiar(ruta, copia_ruta, buffers[k], &lecturas, &escrituras) < 0) {
            unlink(ruta);
            unlink(copia_ruta);
            return fallo("copiar", ruta);
        }
        double t1 = ahora_ms();
        char entidad[32];
        snprintf(entidad, sizeof entidad, "buffer_%zu", buffers[k]);
        snprintf(datos, sizeof datos, "llamadas_read=%ld;llamadas_write=%ld;ms=%.3f", lecturas, escrituras, t1 - t0);
        evento(entidad, "copia", datos);
    }

    /* 5. Limpieza. */
    if (unlink(copia_ruta) < 0 || unlink(ruta) < 0)
        return fallo("unlink", ruta);
    evento("registro", "eliminado", "ok=1");
    return 0;
}
