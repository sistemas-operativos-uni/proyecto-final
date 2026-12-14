CC ?= gcc
CFLAGS ?= -std=c11 -Wall -Wextra -Wpedantic -pthread -O2
PROGRAMAS = lectores_escritores semaforos

.PHONY: all help demo check clean

all: $(PROGRAMAS)

help:
	@echo "all    Compila lectores_escritores y semaforos"
	@echo "demo   Compila y ejecuta una corrida corta de cada programa"
	@echo "clean  Elimina los ejecutables"

%: %.c
	$(CC) $(CFLAGS) -o $@ $<

demo: all
	./lectores_escritores --lectores 3 --escritores 2
	./semaforos --modo todos

check:
	$(CC) --version

clean:
	rm -f *.o $(PROGRAMAS) lectores_escritores.exe semaforos.exe
