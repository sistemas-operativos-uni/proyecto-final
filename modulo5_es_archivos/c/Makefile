CC ?= gcc
CFLAGS ?= -std=c11 -Wall -Wextra -Wpedantic -O2

.PHONY: all demo clean

all: operaciones_io

operaciones_io: operaciones_io.c
	$(CC) $(CFLAGS) -o $@ $<

demo: all
	./operaciones_io --registros 200

clean:
	rm -f operaciones_io operaciones_io.exe *.o
