# Uso:  make experimentos                         (escenario demo ficticio)
#       make experimentos ESCENARIO=murcia N=2000  (datos reales descargados con scripts/descargar_osm.py)
ESCENARIO ?= murcia_demo
N ?= 1000
SEMILLA ?= 1

all: motor

motor:
	$(MAKE) -C engine engine experimentos

experimentos: motor
	mkdir -p resultados
	python3 scripts/exportar_bases.py $(ESCENARIO) resultados/bases.txt
	./engine/experimentos data/$(ESCENARIO)/grafo.graph resultados/bases.txt $(N) $(SEMILLA) resultados | tee resultados/experimentos.txt
	python3 scripts/graficas_experimentos.py resultados

test:
	python3 -m pytest tests -q

clean:
	$(MAKE) -C engine clean
