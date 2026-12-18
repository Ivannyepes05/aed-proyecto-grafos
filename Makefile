# Uso:  make               compila el motor y ./experimentos
#       make descargar     descarga el mapa real de OpenStreetMap (data/murcia/)
#       make verificar     (opcional) comprueba que los datos descargados son correctos
#       make ejecutar      ejecuta los experimentos E1-E4 (resultados/)
#       make mapa          abre la pagina web con el mapa
#       make test          pruebas automaticas
# Opciones: ESCENARIO=murcia  N=1000  SEMILLA=1   (p. ej.  make ejecutar ESCENARIO=murcia N=2000)
CXX := g++
CXXFLAGS := -std=c++17 -O2 -Wall -Wextra -pedantic

ifeq ($(OS),Windows_NT)
  EXE := .exe
  PY ?= python
  LDFLAGS := -static
else
  EXE :=
  PY ?= python3
  LDFLAGS :=
endif

ESC := $(if $(ESCENARIO),--escenario $(ESCENARIO))
PROGRAMA := experimentos$(EXE)

.PHONY: all descargar verificar ejecutar mapa test clean

all: engine/engine$(EXE) $(PROGRAMA)

engine/engine$(EXE): engine/engine.cpp engine/motor.hpp
	$(CXX) $(CXXFLAGS) engine/engine.cpp -o $@ $(LDFLAGS)

$(PROGRAMA): engine/experimentos.cpp engine/motor.hpp
	$(CXX) $(CXXFLAGS) engine/experimentos.cpp -o $@ $(LDFLAGS)

descargar:
	$(PY) scripts/descargar_osm.py $(or $(ESCENARIO),murcia)
	$(PY) scripts/info_dataset.py $(or $(ESCENARIO),murcia)

verificar:
	$(PY) scripts/verificar_datos.py $(or $(ESCENARIO),murcia)

ejecutar: $(PROGRAMA)
	./$(PROGRAMA) $(ESC) --n $(or $(N),1000) --semilla $(or $(SEMILLA),1)

mapa: $(PROGRAMA)
	./$(PROGRAMA) $(ESC) --mapa

test:
	$(PY) -m pytest tests -q

clean:
	rm -f engine/engine engine/engine.exe engine/experimentos engine/experimentos.exe experimentos experimentos.exe
