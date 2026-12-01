# Guía para subir el proyecto a GitHub

El PDF dice que el repositorio es **opcional y adicional** a la memoria en PDF (que sí es obligatoria). Un buen repositorio ayuda a que los profesores reproduzcan vuestros resultados.

## 1. Qué debe contener el repositorio
```
README.md                 cómo instalar, ejecutar y reproducir (ya escrito)
docs/                     dijkstra.md, GUIA_REVISION.md, GUIA_GITHUB.md
engine/                   motor y experimentos en C++ (código fuente, NO binarios)
core/, app.py             lógica y interfaz en Python
scripts/                  descarga de datos, dataset ficticio, gráficas, info del dataset
data/murcia_demo/         dataset FICTICIO de prueba: grafo.graph + region.json + flotas/ + DATASET.md
data/murcia/              dataset REAL: grafo.graph (calles) + region.json (bases, hospitales)
                          + flotas/*.json (ambulancias) + DATASET.md      ← lo generáis vosotros
resultados/               CSV y gráficas de la ejecución FINAL con datos reales
tests/, Makefile, requirements.txt
memoria/                  la memoria en PDF (además de entregarla en el Aula Virtual)
```
No se suben: binarios compilados (`engine/engine`, `engine/experimentos`), `__pycache__`, `.venv` (ya cubierto por `.gitignore`).

## 2. Antes de subir: preparad los datos reales
```
pip install -r requirements.txt osmnx pytest matplotlib
python3 scripts/descargar_osm.py murcia
python3 scripts/info_dataset.py murcia
make experimentos ESCENARIO=murcia N=2000
ls -lh data/murcia/grafo.graph        # mirad el tamaño
```
**Tamaño del dataset.** GitHub rechaza ficheros de más de **100 MB** y avisa a partir de 50 MB.
- Si `grafo.graph` pesa menos de ~50 MB: subidlo tal cual (es lo más reproducible: los resultados corresponden exactamente a ese fichero).
- Si pesa más: comprimidlo (`gzip -k data/murcia/grafo.graph`), subid el `.gz` y añadid al README la orden `gunzip -k data/murcia/grafo.graph.gz`; o reducid el área descargada (`--bbox N S E O`).
- OpenStreetMap cambia con el tiempo: si solo subís el script, otra persona obtendría un mapa distinto. Por eso conviene subir el fichero que usasteis y su huella SHA-256 (en `DATASET.md`).

Dejad también corregidas las coordenadas de `region.json` (bases, zonas, hospitales) y de `flotas/*.json` (ambulancias).

## 3. Crear el repositorio
1. En github.com: **New repository** → nombre p. ej. `aed1-ambulancias-112` → *Private* (podéis hacerlo público después) → **sin** README, `.gitignore` ni licencia (ya los tenéis).
2. Instalad Git (https://git-scm.com; en Windows usad *Git Bash*).
3. Configuración inicial (una sola vez por ordenador):
```
git config --global user.name "Tu Nombre"
git config --global user.email "tu_correo@um.es"
```

## 4. Subir el proyecto (desde la carpeta aed-112)
```
git init
git branch -M main
git add .
git status                 # revisad: no deben aparecer binarios ni __pycache__
git commit -m "Proyecto AED1 T4: asignación de ambulancias 112 con grafos"
git remote add origin https://github.com/TU_USUARIO/aed1-ambulancias-112.git
git push -u origin main
```
GitHub ya no acepta contraseña: al hacer `push` se abre el navegador para iniciar sesión (Git Credential Manager) o podéis usar un *Personal Access Token* o SSH.

## 5. Trabajar en pareja
- Cada uno: `git clone <url>` y trabajar con commits pequeños con mensajes claros (`git commit -m "E2: añade política por línea recta"`).
- Antes de empezar: `git pull`. Al acabar: `git add . && git commit -m "..." && git push`.
- Añadid al compañero en **Settings → Collaborators**. Los commits de cada uno **demuestran la aportación individual** (el PDF exige que quede clara).
- Si el profesor va a revisarlo, añadidlo como colaborador o hacedlo público y poned la URL en la memoria.

## 6. Comprobar que es reproducible (imprescindible)
Simulad que sois el profesor, en otra carpeta:
```
git clone https://github.com/TU_USUARIO/aed1-ambulancias-112.git prueba
cd prueba
pip install -r requirements.txt
make experimentos ESCENARIO=murcia N=2000
python3 -m pytest tests -q
streamlit run app.py
```
Los CSV de `resultados/` deben coincidir con los que subisteis (los milisegundos de E1 pueden variar; el resto, no).

## 7. Cerrar la entrega
```
git tag -a v1.0 -m "Entrega AED1 T4"
git push origin v1.0
```
Poned en la memoria: URL del repositorio, etiqueta `v1.0` y fecha. **Aunque uséis GitHub, subid también la memoria en PDF y el código al Aula Virtual antes del 22 de diciembre.**

## 8. Lo que debe decir el README antes de entregar
- Qué problema resuelve y cómo se ejecuta (ya está).
- De dónde sale el dataset y su atribución: **© colaboradores de OpenStreetMap (ODbL)**.
- Aviso de que `murcia_demo` es ficticio.
- **Uso de IA**: qué herramienta, para qué, qué revisasteis y modificasteis.
- Autores y aportación de cada uno.
- Licencia (opcional; si no ponéis ninguna, nadie tiene permiso legal para reutilizar el código).
