// ============================================================================
//  EXPERIMENTOS (C++)  -  Actividad AED1 Tema 4
//  Reutiliza el motor de grafos (motor.hpp). Todos los experimentos usan un generador pseudoaleatorio PROPIO
//  (xorshift) con semilla fija, de modo que los resultados NO dependen del compilador ni de la libreria estandar
//  y son reproducibles en cualquier maquina (los tiempos en ms, evidentemente, si dependen del equipo).
//
//  Uso: ./experimentos [--escenario NOMBRE] [--n N] [--semilla S] [--salida CARPETA] [--sin-graficas] [--mapa] [--ayuda]
//       (ejecutar desde la carpeta del proyecto; ./experimentos --ayuda explica cada opcion)
//
//  E1  ALGORITMOS: calcular la ETA de k ambulancias a una emergencia con
//        (a) UN Dijkstra inverso desde la emergencia,  (b) k Dijkstra hacia delante,  (c) k A* hacia delante.
//        Se verifica que las tres dan el mismo resultado y se compara tiempo y nodos expandidos.
//  E2  POLITICA DE ASIGNACION: elegir por (A) tiempo desde la POSICION ACTUAL (la de este proyecto),
//        (B) tiempo desde la BASE, (C) distancia en LINEA RECTA desde la posicion actual.
//        Se mide el tiempo REAL de respuesta (desde la posicion actual) de la ambulancia elegida.
//  E3  TAMANO DE FLOTA: tiempo de respuesta frente al numero de ambulancias disponibles.
//  E4  ROBUSTEZ: tiempo de respuesta y % de emergencias atendibles al cortar una fraccion de las vias.
// ============================================================================
#include <chrono>
#include <cstdint>
#include <cstdlib>
#include <filesystem>
#include <iomanip>
#include "motor.hpp"
using namespace std;

// ---------- generador pseudoaleatorio xorshift64* (determinista y portable) ----------
struct Rng {
    uint64_t s;
    explicit Rng(uint64_t semilla) : s(semilla * 0x9E3779B97F4A7C15ULL + 0x1234567ULL) { for (int i = 0; i < 8; i++) next(); }
    uint64_t next() { s ^= s >> 12; s ^= s << 25; s ^= s >> 27; return s * 2685821657736338717ULL; }
    double uni() { return (next() >> 11) * (1.0 / 9007199254740992.0); }       // [0,1)
    int idx(int n) { return (int)(uni() * n); }
};

struct Posicion { int arco; double t; };

struct Muestreador {          // posiciones uniformes sobre la LONGITUD de la red (no sobre el numero de arcos)
    const Grafo& g; vector<double> acum;
    explicit Muestreador(const Grafo& g_) : g(g_) {
        acum.resize(g.arcos.size()); double s = 0;
        for (size_t i = 0; i < g.arcos.size(); i++) { s += g.arcos[i].len; acum[i] = s; }
    }
    Posicion operator()(Rng& r) const {
        double x = r.uni() * acum.back();
        int a = lower_bound(acum.begin(), acum.end(), x) - acum.begin();
        if (a >= (int)g.arcos.size()) a = (int)g.arcos.size() - 1;
        return {a, r.uni()};
    }
};

pair<double, double> coord(const Grafo& g, Posicion p) {
    const Arco& a = g.arcos[p.arco];
    return {g.lat[a.u] + (g.lat[a.v] - g.lat[a.u]) * p.t, g.lon[a.u] + (g.lon[a.v] - g.lon[a.u]) * p.t};
}

double haversine(double la1, double lo1, double la2, double lo2) {
    const double R = 6371000.0, k = PI / 180;
    double dp = (la2 - la1) * k, dl = (lo2 - lo1) * k;
    double a = sin(dp / 2) * sin(dp / 2) + cos(la1 * k) * cos(la2 * k) * sin(dl / 2) * sin(dl / 2);
    return 2 * R * asin(sqrt(a));
}

// ---------- busqueda HACIA DELANTE desde la posicion de UNA ambulancia (Dijkstra o A*) ----------
struct Busqueda { double eta; long expandidos; };

Busqueda adelante(const Grafo& g, Posicion s, Posicion d, bool astar) {
    const vector<double>& w = g.w;
    int b = s.arco, rb = g.rev[b], ta = d.arco, r = g.rev[ta];
    double best = INF;
    // mismo tramo (sin pasar por vertices)
    vector<pair<int, double>> ps = {{b, s.t}}, os;
    if (rb >= 0) ps.push_back({rb, 1 - s.t});
    if (w[ta] < INF) os.push_back({ta, d.t});
    if (r >= 0 && w[r] < INF) os.push_back({r, 1 - d.t});
    for (auto& p : ps) for (auto& o : os)
        if (p.first == o.first && p.second <= o.second + 1e-12 && w[p.first] < INF) best = min(best, (o.second - p.second) * w[p.first]);

    auto [tla, tlo] = coord(g, d);
    auto h = [&](int x) { return astar ? haversine(g.lat[x], g.lon[x], tla, tlo) / g.vmax : 0.0; };
    vector<double> dist(g.n, INF); vector<char> cerrado(g.n, 0);
    typedef pair<double, int> P;
    priority_queue<P, vector<P>, greater<P>> pq;
    auto init = [&](int x, double c) { if (c < dist[x]) { dist[x] = c; pq.push({c + h(x), x}); } };
    if (w[b] < INF) init(g.arcos[b].v, (1 - s.t) * w[b]);
    if (rb >= 0 && w[rb] < INF) init(g.arcos[b].u, s.t * w[rb]);
    long exp = 0;
    while (!pq.empty()) {
        auto [key, x] = pq.top(); pq.pop();
        if (cerrado[x]) continue;
        if (key >= best - 1e-12) break;                 // ningun camino por aqui puede mejorar el mejor candidato
        cerrado[x] = 1; exp++;
        if (x == g.arcos[ta].u && w[ta] < INF) best = min(best, dist[x] + d.t * w[ta]);
        if (x == g.arcos[ta].v && r >= 0 && w[r] < INF) best = min(best, dist[x] + (1 - d.t) * w[r]);
        for (int id : g.ady[x]) {
            if (w[id] == INF) continue;
            init(g.arcos[id].v, dist[x] + w[id]);
        }
    }
    return {best, exp};
}

// ---------- utilidades estadisticas ----------
struct Est { double media, mediana, p90, max; int n; };
Est estadistica(vector<double> v) {
    if (v.empty()) return {0, 0, 0, 0, 0};
    sort(v.begin(), v.end());
    double s = 0; for (double x : v) s += x;
    return {s / v.size(), v[v.size() / 2], v[min(v.size() - 1, (size_t)(0.9 * v.size()))], v.back(), (int)v.size()};
}

double ms_desde(chrono::steady_clock::time_point t0) { return chrono::duration<double, milli>(chrono::steady_clock::now() - t0).count(); }

struct Ambulancia { Posicion pos, base; };

// Flota de k ambulancias. modo 0: posiciones uniformes por toda la red. modo 1: cerca de su base (radio_m).
vector<Ambulancia> crearFlota(const Grafo& g, Muestreador& M, Rng& rng, const vector<Posicion>& bases, int k, int modo, double radio_m) {
    vector<Ambulancia> f;
    for (int i = 0; i < k; i++) {
        Posicion base = bases[i % bases.size()], p = M(rng);
        if (modo == 1) {
            auto [bla, blo] = coord(g, base);
            for (int intento = 0; intento < 5000; intento++) {
                p = M(rng); auto [la, lo] = coord(g, p);
                if (haversine(la, lo, bla, blo) <= radio_m) break;
            }
        }
        f.push_back({p, base});
    }
    return f;
}

vector<double> etas(const Grafo& g, Posicion em, const vector<Posicion>& origenes) {
    vector<Fuente> fs;
    for (size_t i = 0; i < origenes.size(); i++) fs.push_back({(long)i, origenes[i].arco, origenes[i].t});
    vector<double> out;
    for (auto& R : ruta(g, em.arco, em.t, fs)) out.push_back(R.eta);
    return out;      // -1 = sin ruta
}

#ifdef _WIN32
static const char* PYTHON = "python";
#else
static const char* PYTHON = "python3";
#endif

#ifdef _WIN32
static const char* NULO = "NUL";
#else
static const char* NULO = "/dev/null";
#endif

static bool existe(const string& f) { return ifstream(f).good(); }

static void ayuda(const char* prog) {
    cout << "Experimentos de asignacion de ambulancias (E1-E4) sobre un grafo de carreteras.\n\n"
         << "Uso: " << prog << " [opciones]      (desde la carpeta del proyecto)\n\n"
         << "  --escenario NOMBRE  carpeta de data/ a usar (por defecto 'murcia' si esta descargado, si no 'murcia_demo')\n"
         << "  --n N               escenarios aleatorios por experimento (por defecto 1000)\n"
         << "  --semilla S         semilla del generador aleatorio (por defecto 1): misma semilla = mismos resultados\n"
         << "  --salida CARPETA    donde se guardan CSV y graficas (por defecto resultados)\n"
         << "  --sin-graficas      no generar las graficas PNG (no necesita matplotlib)\n"
         << "  --mapa              no ejecuta experimentos: abre en el navegador la pagina web con el mapa del escenario\n"
         << "  --ayuda             muestra esta ayuda\n\n"
         << "Ejemplos:\n  " << prog << "\n  " << prog << " --escenario murcia --n 2000\n  " << prog << " --escenario murcia --mapa\n";
}

int main(int argc, char** argv) {
    int N = 1000; uint64_t semilla = 1; string carpeta = "resultados", escenario; bool mapa = false, graficas = true;
    for (int i = 1; i < argc; i++) {
        string a = argv[i];
        auto valor = [&]() -> string {
            if (i + 1 >= argc) { cerr << "Falta el valor de " << a << " (usa --ayuda)\n"; exit(1); }
            return argv[++i]; };
        if (a == "--ayuda" || a == "-h" || a == "--help") { ayuda(argv[0]); return 0; }
        else if (a == "--escenario") escenario = valor();
        else if (a == "--n") N = atoi(valor().c_str());
        else if (a == "--semilla") semilla = atoll(valor().c_str());
        else if (a == "--salida") carpeta = valor();
        else if (a == "--sin-graficas") graficas = false;
        else if (a == "--mapa") mapa = true;
        else { cerr << "Opcion desconocida: " << a << " (usa --ayuda)\n"; return 1; }
    }
    if (N <= 0) { cerr << "--n debe ser un entero positivo\n"; return 1; }
    if (escenario.empty()) {
        escenario = existe("data/murcia/grafo.graph") ? "murcia" : "murcia_demo";
        if (escenario == "murcia_demo")
            cout << "AVISO: no hay datos reales (data/murcia). Se usa el escenario FICTICIO murcia_demo; ejecuta 'make descargar'.\n";
    }
    string grafo = "data/" + escenario + "/grafo.graph", bases_txt = "data/" + escenario + "/bases.txt";
    if (!existe(grafo)) {
        cerr << "No existe " << grafo << ". Ejecuta desde la carpeta del proyecto y descarga el escenario con 'make descargar'.\n";
        return 1;
    }
    if (mapa) {                                      // abre la interfaz web (Streamlit) con este escenario
#ifdef _WIN32
        _putenv_s("ESCENARIO", escenario.c_str());
#else
        setenv("ESCENARIO", escenario.c_str(), 1);
#endif
        cout << "Abriendo http://localhost:8501 (Ctrl+C para cerrar)...\n";
        return system((string(PYTHON) + " -m streamlit run app.py").c_str()) == 0 ? 0 : 1;
    }
    // las bases salen de region.json: se regeneran siempre para no usar un bases.txt desactualizado
    system((string(PYTHON) + " scripts/exportar_bases.py " + escenario + " " + bases_txt + " > " + NULO).c_str());
    filesystem::create_directories(carpeta);
    Grafo g;
    if (!g.cargar(grafo)) { cerr << "No se puede leer " << grafo << "\n"; return 1; }
    Muestreador M(g);
    cout << fixed << setprecision(3);
    cout << "Escenario: " << escenario << "\nGrafo: " << g.n << " vertices, " << g.arcos.size() << " arcos. N=" << N << " semilla=" << semilla << "\n";

    vector<Posicion> bases;                          // bases ajustadas al tramo mas cercano
    { ifstream in(bases_txt); double la, lo;
      while (in >> la >> lo) { Snap s = snap(g, la, lo); bases.push_back({s.arco, s.t}); } }
    if (bases.empty()) { Rng r(99); for (int i = 0; i < 6; i++) bases.push_back(M(r)); cout << "(sin bases.txt: 6 bases aleatorias)\n"; }
    cout << bases.size() << " bases\n";

    // ------------------------------------------------------------------ E1
    cout << "\n=== E1: ETA de k ambulancias: Dijkstra inverso (1 ejecucion) vs k Dijkstra vs k A* ===\n";
    { ofstream csv(carpeta + "/e1_algoritmos.csv");
      csv << "k,ms_inverso,ms_k_dijkstra,ms_k_astar,nodos_inverso,nodos_k_dijkstra,nodos_k_astar,max_dif_s\n";
      cout << "   k   inverso(ms)  k-Dijkstra(ms)  k-A*(ms)   nodos: inv / kDij / kA*      max|dif|(s)\n";
      int Q = max(10, N / 20);
      for (int k : {5, 10, 25, 50, 100}) {
          Rng rng(semilla * 1000 + k);
          double tI = 0, tD = 0, tA = 0, dif = 0; long nI = 0, nD = 0, nA = 0;
          for (int q = 0; q < Q; q++) {
              Posicion em = M(rng); vector<Posicion> orig; for (int i = 0; i < k; i++) orig.push_back(M(rng));
              vector<Fuente> fs; for (int i = 0; i < k; i++) fs.push_back({i, orig[i].arco, orig[i].t});
              auto t0 = chrono::steady_clock::now(); long e = 0;
              auto res = ruta(g, em.arco, em.t, fs, &e); tI += ms_desde(t0); nI += e;
              t0 = chrono::steady_clock::now(); vector<Busqueda> bd;
              for (auto& o : orig) bd.push_back(adelante(g, o, em, false));
              tD += ms_desde(t0); for (auto& x : bd) nD += x.expandidos;
              t0 = chrono::steady_clock::now(); vector<Busqueda> ba;
              for (auto& o : orig) ba.push_back(adelante(g, o, em, true));
              tA += ms_desde(t0); for (auto& x : ba) nA += x.expandidos;
              for (int i = 0; i < k; i++) {
                  double r = res[i].eta < 0 ? INF : res[i].eta;
                  if (r == INF && bd[i].eta == INF && ba[i].eta == INF) continue;
                  dif = max(dif, max(fabs(r - bd[i].eta), fabs(r - ba[i].eta)));
              }
          }
          cout << setw(4) << k << setw(13) << tI / Q << setw(16) << tD / Q << setw(11) << tA / Q << "   "
               << setw(8) << nI / Q << " /" << setw(8) << nD / Q << " /" << setw(8) << nA / Q << setw(14) << scientific << dif << fixed << "\n";
          csv << k << "," << tI / Q << "," << tD / Q << "," << tA / Q << "," << nI / Q << "," << nD / Q << "," << nA / Q << "," << dif << "\n";
      } }

    // ------------------------------------------------------------------ E2
    cout << "\n=== E2: politica de asignacion (k=10 ambulancias, tiempo REAL de respuesta en minutos) ===\n";
    { ofstream csv(carpeta + "/e2_politicas.csv");
      csv << "modo,politica,media_min,mediana_min,p90_min,max_min,pct_distinta_de_A,extra_medio_min_si_distinta,n\n";
      const char* modos[] = {"dispersa (toda la red)", "cerca de su base (3 km)"};
      const char* pol[] = {"A: menor tiempo desde posicion actual", "B: menor tiempo desde la base", "C: menor distancia en linea recta"};
      for (int modo = 0; modo < 2; modo++) {
          Rng rng(semilla * 77 + modo);
          vector<double> resp[3]; int distinta[3] = {0, 0, 0}; double extra[3] = {0, 0, 0}; int validos = 0;
          for (int q = 0; q < N; q++) {
              auto flota = crearFlota(g, M, rng, bases, 10, modo, 3000.0);
              Posicion em = M(rng);
              vector<Posicion> act, bas; for (auto& a : flota) { act.push_back(a.pos); bas.push_back(a.base); }
              auto eA = etas(g, em, act), eB = etas(g, em, bas);
              auto [ela, elo] = coord(g, em);
              int cand[3] = {-1, -1, -1}; double mejor[3] = {INF, INF, INF};
              for (int i = 0; i < 10; i++) {
                  if (eA[i] < 0) continue;                                  // sin ruta: no puede acudir
                  if (eA[i] < mejor[0]) { mejor[0] = eA[i]; cand[0] = i; }
                  if (eB[i] >= 0 && eB[i] < mejor[1]) { mejor[1] = eB[i]; cand[1] = i; }
                  auto [la, lo] = coord(g, flota[i].pos);
                  double dd = haversine(la, lo, ela, elo);
                  if (dd < mejor[2]) { mejor[2] = dd; cand[2] = i; }
              }
              if (cand[0] < 0 || cand[1] < 0 || cand[2] < 0) continue;
              validos++;
              for (int p = 0; p < 3; p++) {
                  double real = eA[cand[p]] / 60.0;                         // tiempo real: desde la posicion ACTUAL
                  resp[p].push_back(real);
                  if (cand[p] != cand[0]) { distinta[p]++; extra[p] += real - eA[cand[0]] / 60.0; }
              }
          }
          cout << "  Ambulancias " << modos[modo] << "  (" << validos << " escenarios)\n";
          cout << "    politica                                  media  mediana    p90    max   %distinta  extra(min)\n";
          for (int p = 0; p < 3; p++) {
              Est e = estadistica(resp[p]);
              double pct = 100.0 * distinta[p] / max(1, validos), ex = distinta[p] ? extra[p] / distinta[p] : 0;
              cout << "    " << left << setw(40) << pol[p] << right << setw(7) << e.media << setw(8) << e.mediana << setw(8) << e.p90
                   << setw(7) << e.max << setw(10) << pct << setw(11) << ex << "\n";
              csv << "\"" << modos[modo] << "\",\"" << pol[p] << "\"," << e.media << "," << e.mediana << "," << e.p90 << "," << e.max << ","
                  << pct << "," << ex << "," << e.n << "\n";
          }
      } }

    // ------------------------------------------------------------------ E3
    cout << "\n=== E3: tiempo de respuesta (politica A) segun el numero de ambulancias disponibles ===\n";
    { ofstream csv(carpeta + "/e3_flota.csv"); csv << "k,media_min,mediana_min,p90_min,n\n";
      cout << "    k   media  mediana    p90\n";
      for (int k : {1, 2, 3, 5, 8, 12, 20, 30, 50}) {
          Rng rng(semilla * 31 + k); vector<double> v;
          for (int q = 0; q < N; q++) {
              auto flota = crearFlota(g, M, rng, bases, k, 0, 0); Posicion em = M(rng);
              vector<Posicion> act; for (auto& a : flota) act.push_back(a.pos);
              double mejor = INF; for (double e : etas(g, em, act)) if (e >= 0) mejor = min(mejor, e);
              if (mejor < INF) v.push_back(mejor / 60.0);
          }
          Est e = estadistica(v);
          cout << setw(5) << k << setw(8) << e.media << setw(9) << e.mediana << setw(8) << e.p90 << "\n";
          csv << k << "," << e.media << "," << e.mediana << "," << e.p90 << "," << e.n << "\n";
      } }

    // ------------------------------------------------------------------ E4
    cout << "\n=== E4: robustez ante cortes de via (k=10, se cortan calles completas al azar) ===\n";
    { ofstream csv(carpeta + "/e4_cortes.csv"); csv << "pct_cortado,pct_atendibles,media_min,p90_min,n\n";
      cout << "  %cortado  %atendibles   media    p90\n";
      for (double pc : {0.0, 2.0, 5.0, 10.0, 20.0, 30.0}) {
          Rng rng(semilla * 13 + (uint64_t)pc); vector<double> v; int atendibles = 0, total = 0;
          for (int q = 0; q < N; q++) {
              vector<int> cortados;
              for (size_t a = 0; a < g.arcos.size(); a++)
                  if ((g.rev[a] < 0 || (int)a < g.rev[a]) && rng.uni() * 100 < pc) {
                      cortados.push_back(a); if (g.rev[a] >= 0) cortados.push_back(g.rev[a]); }
              for (int a : cortados) { g.bloqueado[a] = 1; g.recalcular(a); }
              auto flota = crearFlota(g, M, rng, bases, 10, 0, 0); Posicion em = M(rng);
              vector<Posicion> act; for (auto& a : flota) act.push_back(a.pos);
              double mejor = INF; for (double e : etas(g, em, act)) if (e >= 0) mejor = min(mejor, e);
              total++; if (mejor < INF) { atendibles++; v.push_back(mejor / 60.0); }
              for (int a : cortados) { g.bloqueado[a] = 0; g.recalcular(a); }
          }
          Est e = estadistica(v);
          cout << setw(8) << pc << setw(13) << 100.0 * atendibles / total << setw(9) << e.media << setw(8) << e.p90 << "\n";
          csv << pc << "," << 100.0 * atendibles / total << "," << e.media << "," << e.p90 << "," << e.n << "\n";
      } }
    cout << "\nCSV en " << carpeta << "/\n";
    if (graficas) {
        cout << flush;                               // que la salida no se mezcle con la de Python
        int rc = system((string(PYTHON) + " scripts/graficas_experimentos.py " + carpeta).c_str());
        if (rc != 0) cout << "(No se pudieron generar las graficas: instala matplotlib con 'pip install -r requirements.txt')\n";
    }
    return 0;
}
